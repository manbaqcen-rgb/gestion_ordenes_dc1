from django.conf import settings
from django.db import models

from core.models import BaseModel


class Radicado(BaseModel):
    """
    Origen del requerimiento. NO es único frente a las Órdenes:
    un mismo radicado puede dar lugar a varias Órdenes de Servicio
    (ej. un servicio correctivo + una compra de material aparte).
    """
    numero = models.CharField(max_length=30, db_index=True)
    negocio = models.ForeignKey(
        "negocios.Negocio", on_delete=models.PROTECT, related_name="radicados"
    )
    equipo = models.ForeignKey(
        "negocios.Equipo",
        on_delete=models.PROTECT,
        related_name="radicados",
        null=True,
        blank=True,
    )
    descripcion = models.TextField()
    fecha_radicado = models.DateField()
    asignado_a = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="radicados_asignados",
    )

    class Meta:
        verbose_name_plural = "Radicados"
        ordering = ["-fecha_radicado"]
        indexes = [models.Index(fields=["numero"])]

    def __str__(self):
        return self.numero
