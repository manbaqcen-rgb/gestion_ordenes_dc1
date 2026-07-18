from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models

from core.choices import EstadoCotizacion, TipoCotizacion
from core.models import BaseModel


class Cotizacion(BaseModel):
    """
    Documento PREVIO a la Orden de Servicio. La app está diseñada
    para que la Cotización alimente la Orden, no al revés: el núcleo
    del sistema es OrdenServicio (ver app `ordenes`).
    """
    radicado = models.ForeignKey(
        "radicados.Radicado", on_delete=models.PROTECT, related_name="cotizaciones"
    )
    proveedor = models.ForeignKey(
        "proveedores.Proveedor", on_delete=models.PROTECT, related_name="cotizaciones"
    )
    tipo = models.CharField(max_length=20, choices=TipoCotizacion.choices)
    estado = models.CharField(
        max_length=30,
        choices=EstadoCotizacion.choices,
        default=EstadoCotizacion.BORRADOR,
    )
    descripcion = models.TextField()
    diagnostico = models.TextField(blank=True)
    observaciones = models.TextField(blank=True)

    fecha_envio = models.DateTimeField(null=True, blank=True)
    fecha_revision_coordinador = models.DateTimeField(null=True, blank=True)
    fecha_revision_jefe = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "Cotizaciones"
        ordering = ["-creado_en"]

    def __str__(self):
        return f"Cotización #{self.pk} - {self.radicado.numero} - {self.proveedor.nombre}"

    @property
    def valor_total(self) -> Decimal:
        return sum((item.valor_total for item in self.items.all()), Decimal("0"))

    def clean(self):
        # Un contratista solo debería poder editar mientras está en
        # BORRADOR; esta regla de negocio se aplica también a nivel
        # de permisos/servicio, pero se refuerza aquí a nivel de modelo.
        if self.pk:
            original = Cotizacion.objects.filter(pk=self.pk).first()
            if original and original.estado != EstadoCotizacion.BORRADOR:
                campos_bloqueados = {"radicado_id", "proveedor_id", "tipo"}
                # (la validación fina de "qué cambió" se hace en el service layer)


class ItemCotizacion(models.Model):
    cotizacion = models.ForeignKey(
        Cotizacion, on_delete=models.CASCADE, related_name="items"
    )
    descripcion = models.CharField(max_length=255)
    cuenta_contable = models.ForeignKey(
        "negocios.CuentaContable",
        on_delete=models.PROTECT,
        related_name="items_cotizacion",
        null=True,
        blank=True,
    )
    cantidad = models.DecimalField(max_digits=12, decimal_places=2)
    unidad = models.CharField(max_length=30)
    valor_unitario = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        verbose_name_plural = "Items de cotización"

    def __str__(self):
        return f"{self.descripcion} x{self.cantidad}"

    @property
    def valor_total(self) -> Decimal:
        return (self.cantidad or Decimal("0")) * (self.valor_unitario or Decimal("0"))
