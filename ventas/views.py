# ventas/views.py — W08 + W12 (PDF con WeasyPrint)
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse_lazy
from django.views.generic import DeleteView, DetailView, ListView

from .forms import DetalleVentaForm, VentaForm
from .models import DetalleVenta, Venta


def crear_venta(request):
    """Crea un encabezado de venta con una línea de detalle.

    GET  → muestra los dos formularios vacíos.
    POST → valida ambos, guarda si correctos, muestra errores si no.

    Protección: redirige a login si no autenticado.
    Nota: para múltiples líneas usar formsets (implementar en Espiral 5).
    """
    if not request.user.is_authenticated:
        return redirect(
            f"{settings.LOGIN_URL}?next={request.path}"
        )

    venta_form = VentaForm(request.POST or None)
    detalle_form = DetalleVentaForm(request.POST or None)

    if request.method == 'POST':
        if venta_form.is_valid() and detalle_form.is_valid():
            venta = venta_form.save()
            detalle = detalle_form.save(commit=False)
            detalle.venta = venta
            # precio_unitario se auto-captura en save() si es None
            detalle.save()
            messages.success(
                request,
                f'Venta #{venta.pk} registrada. '
                f'Total: ${venta.total:.2f}'
            )
            return redirect('ventas:detalle', venta_id=venta.pk)

    return render(request, 'ventas/crear.html', {
        'venta_form': venta_form,
        'detalle_form': detalle_form,
    })


class VentaDeleteView(LoginRequiredMixin, DeleteView):
    """Confirmación y borrado de una venta (y sus detalles en cascada)."""

    model = Venta
    template_name = 'ventas/eliminar.html'
    pk_url_kwarg = 'venta_id'
    success_url = reverse_lazy('ventas:lista')

    def form_valid(self, form):
        pk = self.object.pk
        response = super().form_valid(form)
        messages.success(self.request, f'Venta #{pk} eliminada.')
        return response


class VentaListView(ListView):
    model = Venta
    template_name = 'ventas/lista.html'
    context_object_name = 'ventas'
    ordering = ['-pk']


class VentaDetailView(DetailView):
    model = Venta
    template_name = 'ventas/detalle.html'
    context_object_name = 'venta'
    pk_url_kwarg = 'venta_id'


# ── W12: PDF con xhtml2pdf (sin Docker) ─────────────────────────────
def _resolver_recurso(uri, rel):
    """link_callback de xhtml2pdf: convierte /media/ y /static/ en rutas del disco."""
    import os

    from django.conf import settings

    media_url = settings.MEDIA_URL or '/media/'
    static_url = settings.STATIC_URL or '/static/'
    if uri.startswith(media_url) and getattr(settings, 'MEDIA_ROOT', None):
        return os.path.join(settings.MEDIA_ROOT, uri[len(media_url):])
    if uri.startswith(static_url) and getattr(settings, 'STATIC_ROOT', None):
        return os.path.join(settings.STATIC_ROOT, uri[len(static_url):])
    return uri


@login_required
def venta_pdf(request, venta_id: int) -> HttpResponse:
    """Genera la factura de una venta en PDF (xhtml2pdf, sin Docker)."""
    import os

    from django.template.loader import get_template
    from xhtml2pdf import pisa

    from configuracion.models import ConfiguracionERP

    venta = get_object_or_404(
        Venta.objects.select_related('cliente')
        .prefetch_related('detalles__producto'),
        pk=venta_id,
    )
    config = ConfiguracionERP.get_instance()

    # venta.total = suma de subtotales (sin IVA). El IVA se calcula aparte.
    subtotal = venta.total
    iva = (subtotal * config.iva_porcentaje / Decimal('100')).quantize(
        Decimal('0.01')
    )
    total = subtotal + iva

    # Logo (opcional): solo si existe el campo y el archivo está en disco
    logo_path = None
    logo = getattr(config, 'logo', None)
    if logo:
        try:
            if os.path.exists(logo.path):
                logo_path = logo.path
        except Exception:
            logo_path = None

    html = get_template('ventas/factura_pdf.html').render(
        {
            'venta': venta,
            'config': config,
            'hoy': date.today(),
            'logo_path': logo_path,
            'subtotal': subtotal,
            'iva': iva,
            
            'total': total,
            'total_con_iva': total,
        },
        request,
    )

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        f'inline; filename="factura_{venta.pk:05d}.pdf"'
    )
    estado = pisa.CreatePDF(
        html, dest=response, link_callback=_resolver_recurso, encoding='utf-8'
    )
    if estado.err:
        return HttpResponse('Error al generar el PDF.', status=500)
    return response