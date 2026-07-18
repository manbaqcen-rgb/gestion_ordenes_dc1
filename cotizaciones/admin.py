from django.contrib import admin

from .models import Cotizacion, ItemCotizacion


class ItemCotizacionInline(admin.TabularInline):
    model = ItemCotizacion
    extra = 1


@admin.register(Cotizacion)
class CotizacionAdmin(admin.ModelAdmin):
    list_display = ("id", "radicado", "proveedor", "tipo", "estado", "valor_total")
    list_filter = ("estado", "tipo")
    search_fields = ("radicado__numero", "proveedor__nombre")
    inlines = [ItemCotizacionInline]
