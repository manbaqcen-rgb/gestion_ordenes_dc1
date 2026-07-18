from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class HistorialEvento(models.Model):
    """
    Bitácora inmutable: nunca se edita ni se borra un registro de
    aquí (ni siquiera con soft delete). Se usa relación genérica
    para poder trazar eventos sobre Cotizacion, OrdenServicio,
    Radicado, Usuario, etc. desde una sola tabla.
    """
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="eventos"
    )
    fecha = models.DateTimeField(auto_now_add=True)
    accion = models.CharField(max_length=100)
    ip = models.GenericIPAddressField(null=True, blank=True)
    estado_anterior = models.CharField(max_length=50, blank=True)
    estado_nuevo = models.CharField(max_length=50, blank=True)
    observaciones = models.TextField(blank=True)

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    objeto_relacionado = GenericForeignKey("content_type", "object_id")

    class Meta:
        verbose_name_plural = "Historial de eventos"
        ordering = ["-fecha"]
        indexes = [models.Index(fields=["content_type", "object_id"])]

    def __str__(self):
        return f"{self.fecha:%Y-%m-%d %H:%M} - {self.usuario} - {self.accion}"
