# ventas/views.py
"""Vistas de la app ventas — W07 + factura PDF (W12).

Lectura: VentaListView y VentaDetailView.
Escritura (crear_venta): W08.
PDF: venta_pdf (xhtml2pdf).
"""
import os
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.template.loader import get_template
from django.views.generic import DetailView, ListView
from xhtml2pdf import pisa
from django.template.loader import render_to_string
from io import BytesIO

from configuracion.models import ConfiguracionERP
from .models import Venta
from urllib.parse import urlparse   


class VentaListView(ListView):
    """Lista paginada de ventas en orden cronológico inverso."""

    model               = Venta
    template_name       = 'ventas/lista.html'
    context_object_name = 'ventas'
    paginate_by         = 20

    def get_queryset(self):
        """Pre-carga cliente para evitar N+1 en la tabla de ventas."""
        return (
            Venta.objects
            .select_related('cliente')
            .order_by('-fecha')
        )


class VentaDetailView(DetailView):
    """Detalle de una venta con todas sus líneas de producto."""

    model               = Venta
    template_name       = 'ventas/detalle.html'
    context_object_name = 'venta'
    pk_url_kwarg        = 'venta_id'

    def get_queryset(self):
        """Pre-carga cliente y prefetch líneas de detalle."""
        return (
            Venta.objects
            .select_related('cliente')
            .prefetch_related('detalles__producto')
        )


# ── Factura en PDF (W12) ──────────────────────────────────────────────────

def _resolver_recurso(uri: str, rel: str) -> str:
    """link_callback de xhtml2pdf: convierte URLs /media/... y /static/...
    en rutas absolutas del disco para que el motor encuentre las imágenes.
    """
    if settings.MEDIA_URL and uri.startswith(settings.MEDIA_URL):
        ruta = os.path.join(settings.MEDIA_ROOT, uri[len(settings.MEDIA_URL):])
    elif settings.STATIC_URL and uri.startswith(settings.STATIC_URL):
        ruta = os.path.join(settings.STATIC_ROOT, uri[len(settings.STATIC_URL):])
    else:
        return uri            # URL externa o ruta ya absoluta
    return ruta


@login_required
def venta_pdf(request, venta_id: int) -> HttpResponse:
    """Genera y descarga la factura de una venta en PDF (xhtml2pdf)."""
    venta = get_object_or_404(
        Venta.objects
        .select_related('cliente')
        .prefetch_related('detalles__producto'),
        pk=venta_id,
    )
    config = ConfiguracionERP.get_instance()

    subtotal = venta.total
    iva      = (subtotal * config.iva_porcentaje / Decimal('100')).quantize(Decimal('0.01'))
    total    = subtotal + iva

    # El logo solo se incluye si el archivo existe físicamente en disco
    logo_path = None
    if config.logo:
        try:
            if os.path.exists(config.logo.path):
                logo_path = config.logo.path
        except (ValueError, NotImplementedError):
            logo_path = None     # storage remoto (S3): no hay ruta local

    contexto = {
        'venta':     venta,
        'config':    config,
        'subtotal':  subtotal,
        'iva':       iva,
        'total':     total,
        'logo_path': logo_path,
        'hoy':       date.today(),
    }
    html = get_template('ventas/factura_pdf.html').render(contexto)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="factura_{venta.pk:05d}.pdf"'
    )
    estado = pisa.CreatePDF(src=html, dest=response, link_callback=_resolver_recurso, encoding='utf-8')
    if estado.err:
        return HttpResponse('Error al generar el PDF.', status=500)
    return response

def _resolver_ruta(uri, rel):
    """Convierte /media/... y /static/... en rutas de disco para xhtml2pdf."""
    path = urlparse(uri).path
    if path.startswith(settings.MEDIA_URL):
        return str(settings.MEDIA_ROOT / path[len(settings.MEDIA_URL):])
    if path.startswith(settings.STATIC_URL):
        return str(settings.STATIC_ROOT / path[len(settings.STATIC_URL):])
    return uri


@login_required
def venta_pdf(request, venta_id: int) -> HttpResponse:
    """Descarga la factura de una venta en PDF (motor xhtml2pdf)."""
    venta = get_object_or_404(
        Venta.objects.select_related('cliente')
             .prefetch_related('detalles__producto'),
        pk=venta_id,
    )
    config   = ConfiguracionERP.get_instance()
    subtotal = venta.total
    iva      = (subtotal * config.iva_porcentaje / Decimal('100')).quantize(Decimal('0.01'))

    html = render_to_string('ventas/factura_pdf.html', {
        'venta': venta, 'config': config, 'hoy': date.today(),
        'subtotal': subtotal, 'iva': iva, 'total': subtotal + iva,
    })

    buffer = BytesIO()
    resultado = pisa.CreatePDF(src=html, dest=buffer, link_callback=_resolver_ruta)
    if resultado.err:
        return HttpResponse('Error al generar el PDF', status=500)

    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="factura_{venta.pk:05d}.pdf"'
    return response