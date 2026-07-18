"""
URL configuration for gestion_ordenes project.

Por ahora solo se expone /admin/ para poder operar el sistema desde
ya con el flujo completo (crear proveedores, radicados, cotizaciones,
aprobar y ver la Orden con su consecutivo). Las vistas HTMX/Bootstrap
del flujo web (cotizacion -> aprobación -> PDF) y los endpoints DRF
se agregan en la siguiente iteración, junto con las apps `dashboard`
y `reportes`.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path('', RedirectView.as_view(url='/usuarios/post-login/', permanent=False)),
    path('admin/', admin.site.urls),
    path('usuarios/', include('usuarios.urls')),
    path('cotizaciones/', include('cotizaciones.urls')),
    path('ordenes/', include('ordenes.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
