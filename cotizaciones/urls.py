from django.urls import path

from . import views

app_name = "cotizaciones"

urlpatterns = [
    path("", views.MisCotizacionesListView.as_view(), name="mis_cotizaciones"),
    path("nueva/", views.crear_cotizacion, name="crear"),
    path("items/agregar-fila/", views.agregar_fila_item, name="agregar_fila_item"),
    path("<int:pk>/", views.CotizacionDetailView.as_view(), name="detalle"),
    path("<int:pk>/editar/", views.editar_cotizacion, name="editar"),
    path("<int:pk>/enviar/", views.enviar_cotizacion, name="enviar"),
]
