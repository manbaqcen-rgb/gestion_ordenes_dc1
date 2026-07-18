from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models

from core.choices import TipoAdjunto
from core.models import BaseModel


class Adjunto(BaseModel):
    """
    Relación genérica para poder adjuntar archivos tanto a una
    Cotizacion como a una OrdenServicio (o a futuro, Radicado) sin
    duplicar el modelo por cada caso.
    """
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    contenido_relacionado = GenericForeignKey("content_type", "object_id")

    archivo = models.FileField(upload_to="adjuntos/%Y/%m/")
    nombre_original = models.CharField(max_length=255)
    tipo = models.CharField(max_length=10, choices=TipoAdjunto.choices)
    peso_bytes = models.PositiveIntegerField(default=0)
    subido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="adjuntos_subidos"
    )

    class Meta:
        verbose_name_plural = "Adjuntos"
        indexes = [models.Index(fields=["content_type", "object_id"])]

    def __str__(self):
        return self.nombre_original
