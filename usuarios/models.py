from django.contrib.auth.models import AbstractUser
from django.db import models

from core.choices import Rol


class Usuario(AbstractUser):
    """
    Usuario del sistema. Extiende el usuario base de Django para
    incorporar el rol de negocio (Administrador, Coordinador, Jefe,
    Contratista).

    - `zona`: aplica a Coordinador/Jefe/Administrador para saber sobre
      qué zona(s) operan (se maneja como M2M porque un coordinador
      puede cubrir varias zonas, p.ej. un distrito con varias plazas).
    - `proveedor`: solo aplica a usuarios con rol CONTRATISTA. Es lo
      que permite filtrar "solo ve sus propios trabajos" a nivel de
      queryset en las vistas/servicios de cotizaciones.
    """
    rol = models.CharField(max_length=20, choices=Rol.choices)
    zonas = models.ManyToManyField(
        "negocios.Zona", blank=True, related_name="usuarios"
    )
    proveedor = models.OneToOneField(
        "proveedores.Proveedor",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="usuario",
        help_text="Solo se diligencia si rol = CONTRATISTA",
    )
    telefono = models.CharField(max_length=30, blank=True)
    activo_sistema = models.BooleanField(default=True)

    def es_administrador(self):
        return self.rol == Rol.ADMINISTRADOR

    def es_coordinador(self):
        return self.rol == Rol.COORDINADOR

    def es_jefe(self):
        return self.rol == Rol.JEFE

    def es_contratista(self):
        return self.rol == Rol.CONTRATISTA

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_rol_display()})"
