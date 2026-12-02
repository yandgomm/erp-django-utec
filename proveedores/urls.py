"""URLs de la app proveedores - W08 (CRUD completo)."""
from django.urls import path
from django.views.generic import TemplateView

from . import views

app_name = 'proveedores'

urlpatterns = [
    # Lectura (W07)
    path('', views.ProveedorListView.as_view(), name='lista'),
    path('<int:proveedor_id>/', views.ProveedorDetailView.as_view(), name='detalle'),

    # Escritura (W08)
    path('nuevo/', views.ProveedorCreateView.as_view(), name='crear'),
    path('<int:proveedor_id>/editar/', views.ProveedorUpdateView.as_view(), name='editar'),
    path('<int:proveedor_id>/eliminar/', views.ProveedorDeleteView.as_view(), name='eliminar'),

    # alias inicio
    path('inicio/', TemplateView.as_view(template_name='proveedores/index.html'), name='inicio'),
]