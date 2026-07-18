from django.contrib import admin

from .models import Radicado


@admin.register(Radicado)
class RadicadoAdmin(admin.ModelAdmin):
    list_display = ("numero", "negocio", "equipo", "fecha_radicado", "asignado_a")
    search_fields = ("numero",)
    list_filter = ("negocio__zona",)
