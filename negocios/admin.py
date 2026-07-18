from django.contrib import admin

from .models import CentroCosto, Ciudad, CuentaContable, Equipo, Negocio, Sistema, Zona

admin.site.register(Zona)
admin.site.register(Ciudad)
admin.site.register(Negocio)
admin.site.register(Sistema)
admin.site.register(Equipo)
admin.site.register(CuentaContable)
admin.site.register(CentroCosto)
