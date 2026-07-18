from django.db import models

from core.models import BaseModel


class Zona(BaseModel):
    """
    Zona de operación (Centro, Sur, Norte, Compras, etc.).
    `prefijo` es la letra que antecede el consecutivo de la Orden
    de Servicio (C501, N488, S512, F298...).
    """
    nombre = models.CharField(max_length=100, unique=True)
    prefijo = models.CharField(max_length=5, unique=True)

    class Meta:
        verbose_name_plural = "Zonas"
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} ({self.prefijo})"


class Ciudad(BaseModel):
    nombre = models.CharField(max_length=100)
    departamento = models.CharField(max_length=100, blank=True)

    class Meta:
        verbose_name_plural = "Ciudades"
        unique_together = ("nombre", "departamento")

    def __str__(self):
        return self.nombre


class Negocio(BaseModel):
    """Punto de venta / unidad de negocio (PDV)."""
    nombre = models.CharField(max_length=150)
    codigo = models.CharField(max_length=30, unique=True)
    ciudad = models.ForeignKey(Ciudad, on_delete=models.PROTECT, related_name="negocios")
    zona = models.ForeignKey(Zona, on_delete=models.PROTECT, related_name="negocios")
    direccion = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name_plural = "Negocios"
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class Sistema(BaseModel):
    """Sistema al que pertenece un equipo (Refrigeración, Hornos, Eléctrico...)."""
    nombre = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name_plural = "Sistemas"

    def __str__(self):
        return self.nombre


class Equipo(BaseModel):
    nombre = models.CharField(max_length=150)
    sistema = models.ForeignKey(Sistema, on_delete=models.PROTECT, related_name="equipos")
    negocio = models.ForeignKey(
        Negocio, on_delete=models.PROTECT, related_name="equipos", null=True, blank=True
    )
    codigo_activo = models.CharField(max_length=50, blank=True)

    class Meta:
        verbose_name_plural = "Equipos"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class CuentaContable(BaseModel):
    codigo = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=150)

    class Meta:
        verbose_name_plural = "Cuentas contables"
        ordering = ["codigo"]

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class CentroCosto(BaseModel):
    codigo = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=150)

    class Meta:
        verbose_name_plural = "Centros de costo"
        ordering = ["codigo"]

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"
