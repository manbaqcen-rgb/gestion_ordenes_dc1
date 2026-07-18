from django.urls import path

from . import views

app_name = "ordenes"

urlpatterns = [
    path("coordinador/", views.BandejaCoordinadorListView.as_view(), name="bandeja_coordinador"),
    path("coordinador/<int:pk>/revisar/", views.revisar_cotizacion_coordinador, name="revisar_coordinador"),
    path("jefe/", views.BandejaJefeListView.as_view(), name="bandeja_jefe"),
    path("jefe/<int:pk>/revisar/", views.revisar_orden_jefe, name="revisar_jefe"),
    path("<int:pk>/pdf/", views.descargar_pdf_orden, name="pdf_orden"),
    path("", views.ListaOrdenesListView.as_view(), name="lista_ordenes"),
]
