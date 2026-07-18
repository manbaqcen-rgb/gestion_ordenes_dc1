from django.contrib import admin

from .models import HistorialEvento


@admin.register(HistorialEvento)
class HistorialEventoAdmin(admin.ModelAdmin):
    list_display = ("fecha", "usuario", "accion", "estado_anterior", "estado_nuevo")
    list_filter = ("accion",)
    readonly_fields = [f.name for f in HistorialEvento._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
