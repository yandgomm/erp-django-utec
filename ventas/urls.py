"""URLs de la app ventas - W08 + W12 (PDF)."""
from django.urls import path
from django.views.generic import TemplateView

from . import views

app_name = 'ventas'

urlpatterns = [
    # Lectura (W07)
    path('', views.VentaListView.as_view(), name='lista'),
    path('<int:venta_id>/', views.VentaDetailView.as_view(), name='detalle'),

    # Escritura (W08)
    path('nueva/', views.crear_venta, name='crear'),
    path('<int:venta_id>/eliminar/', views.VentaDeleteView.as_view(), name='eliminar'),

    # PDF (W12)
    path('<int:venta_id>/pdf/', views.venta_pdf, name='pdf'),

    # alias inicio
    path('inicio/', TemplateView.as_view(template_name='ventas/index.html'), name='inicio'),
]