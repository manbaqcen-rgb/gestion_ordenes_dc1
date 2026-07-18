from django.contrib import admin

from .models import ConsecutivoZona, OrdenServicio


@admin.register(ConsecutivoZona)
class ConsecutivoZonaAdmin(admin.ModelAdmin):
    list_display = ("zona", "ultimo_numero")


@admin.register(OrdenServicio)
class OrdenServicioAdmin(admin.ModelAdmin):
    list_display = ("consecutivo", "zona", "cotizacion", "encargado", "estado", "total", "fecha_generacion")
    list_filter = ("zona", "estado")
    search_fields = ("consecutivo",)
    readonly_fields = ("consecutivo", "fecha_generacion")
