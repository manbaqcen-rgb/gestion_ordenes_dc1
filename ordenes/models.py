from django.conf import settings
from django.db import models

from core.choices import EstadoCotizacion
from core.models import BaseModel


class ConsecutivoZona(BaseModel):
    """
    Guarda el último número emitido POR ZONA (Centro, Sur, Norte,
    Compras...). Esta tabla es la que se bloquea con
    `select_for_update()` dentro de una transacción para garantizar
    que dos coordinadores aprobando al mismo tiempo nunca obtengan
    el mismo consecutivo (ver ordenes/services.py::generar_consecutivo).
    """
    zona = models.OneToOneField(
        "negocios.Zona", on_delete=models.PROTECT, related_name="consecutivo"
    )
    ultimo_numero = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name_plural = "Consecutivos por zona"

    def __str__(self):
        return f"{self.zona.prefijo}{self.ultimo_numero}"


class OrdenServicio(BaseModel):
    """
    Documento OFICIAL y núcleo del sistema. Se crea únicamente cuando
    el Coordinador aprueba la Cotización asociada (regla de negocio
    aplicada en ordenes/services.py, nunca directamente vía
    OrdenServicio.objects.create() desde una vista).
    """
    cotizacion = models.OneToOneField(
        "cotizaciones.Cotizacion", on_delete=models.PROTECT, related_name="orden"
    )
    zona = models.ForeignKey(
        "negocios.Zona", on_delete=models.PROTECT, related_name="ordenes"
    )
    # Consecutivo oficial, ej: "C501". Null/blank hasta el momento de
    # la aprobación del coordinador; único a nivel de toda la tabla.
    consecutivo = models.CharField(
        max_length=20, unique=True, null=True, blank=True, db_index=True
    )

    cuenta_contable = models.ForeignKey(
        "negocios.CuentaContable", on_delete=models.PROTECT, related_name="ordenes"
    )
    centro_costo = models.ForeignKey(
        "negocios.CentroCosto", on_delete=models.PROTECT, related_name="ordenes"
    )
    # El encargado SIEMPRE es el coordinador que aprueba; nunca lo
    # diligencia el contratista (se asigna automáticamente en el service).
    encargado = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="ordenes_a_cargo"
    )

    estado = models.CharField(
        max_length=30,
        choices=EstadoCotizacion.choices,
        default=EstadoCotizacion.PENDIENTE_JEFE,
    )

    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    descuento = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    iva = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    fecha_generacion = models.DateTimeField(auto_now_add=True)
    fecha_aprobacion_jefe = models.DateTimeField(null=True, blank=True)
    observaciones = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Órdenes de servicio"
        ordering = ["-fecha_generacion"]

    def __str__(self):
        return self.consecutivo or f"Orden (pendiente de consecutivo) #{self.pk}"
