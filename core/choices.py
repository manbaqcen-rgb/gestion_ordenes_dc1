"""
Choices centralizados del sistema.

Se mantienen en `core` para que ninguna otra app tenga que importar
de otra app de negocio solo para reutilizar un choice (evita
dependencias cruzadas innecesarias).
"""
from django.db import models


class Rol(models.TextChoices):
    ADMINISTRADOR = "ADMINISTRADOR", "Administrador"
    COORDINADOR = "COORDINADOR", "Coordinador"
    JEFE = "JEFE", "Jefe"
    CONTRATISTA = "CONTRATISTA", "Contratista"


class TipoCotizacion(models.TextChoices):
    PROYECTO = "PROYECTO", "Proyecto"
    CORRECTIVO = "CORRECTIVO", "Correctivo"
    PREVENTIVO = "PREVENTIVO", "Preventivo"


class EstadoCotizacion(models.TextChoices):
    """
    Estados del flujo. OJO: el consecutivo de la Orden de Servicio
    solo se genera en la transición DEVUELTA/PENDIENTE_COORDINADOR
    -> APROBADA_COORDINADOR. Ver ordenes/services.py.
    """
    BORRADOR = "BORRADOR", "Borrador"
    ENVIADA = "ENVIADA", "Enviada"
    PENDIENTE_COORDINADOR = "PENDIENTE_COORDINADOR", "Pendiente Coordinador"
    DEVUELTA = "DEVUELTA", "Devuelta"
    APROBADA_COORDINADOR = "APROBADA_COORDINADOR", "Aprobada Coordinador"
    PENDIENTE_JEFE = "PENDIENTE_JEFE", "Pendiente Jefe"
    RECHAZADA_JEFE = "RECHAZADA_JEFE", "Rechazada Jefe"
    APROBADA = "APROBADA", "Aprobada"
    FINALIZADA = "FINALIZADA", "Finalizada"
    ANULADA = "ANULADA", "Anulada"


class TipoAdjunto(models.TextChoices):
    PDF = "PDF", "PDF"
    EXCEL = "EXCEL", "Excel"
    WORD = "WORD", "Word"
    FOTO = "FOTO", "Foto"
    VIDEO = "VIDEO", "Video"
    ZIP = "ZIP", "ZIP"
    OTRO = "OTRO", "Otro"
