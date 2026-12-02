"""URLs de la app clientes - W08 (CRUD completo)."""
from django.urls import path
from django.views.generic import TemplateView

from . import views

app_name = 'clientes'

urlpatterns = [
    # Lectura (W07)
    path('', views.ClienteListView.as_view(), name='lista'),
    path('<int:cliente_id>/', views.ClienteDetailView.as_view(), name='detalle'),

    # Escritura (W08)
    path('nuevo/', views.ClienteCreateView.as_view(), name='crear'),
    path('<int:cliente_id>/editar/', views.ClienteUpdateView.as_view(), name='editar'),
    path('<int:cliente_id>/eliminar/', views.ClienteDeleteView.as_view(), name='eliminar'),

    # alias inicio
    path('inicio/', TemplateView.as_view(template_name='clientes/index.html'), name='inicio'),
]