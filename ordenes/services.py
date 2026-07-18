"""
Capa de servicios de `ordenes`.

Regla de negocio central del sistema (NO debe romperse):

    El consecutivo de la Orden de Servicio NUNCA se genera al crear
    la cotización, ni al enviarla, ni mientras está pendiente. Se
    genera UNICAMENTE en el instante en que el Coordinador aprueba,
    porque es ahí cuando la Orden pasa a ser un documento oficial.
    Esto evita "quemar" consecutivos con cotizaciones rechazadas o
    canceladas.

Por eso toda la lógica vive aquí y NO en un save()/signal de
Cotizacion: así queda explícita, testeable y fácil de auditar, y
nunca se llama accidentalmente OrdenServicio.objects.create() desde
una vista sin pasar por este flujo.
"""
from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from core.choices import EstadoCotizacion, Rol
from cotizaciones.models import Cotizacion
from negocios.models import CentroCosto, CuentaContable, Zona
from ordenes.models import ConsecutivoZona, OrdenServicio


def generar_consecutivo(zona: Zona) -> str:
    """
    Genera el siguiente consecutivo oficial para una zona de forma
    segura ante concurrencia.

    `select_for_update()` bloquea la fila de ConsecutivoZona hasta
    que termine la transacción, así que si dos coordinadores aprueban
    al mismo tiempo en la misma zona, el segundo espera a que el
    primero libere el lock antes de leer `ultimo_numero`. Nunca se
    repite ni se salta un número.

    Debe llamarse SIEMPRE dentro de una transaction.atomic() (lo
    garantiza aprobar_cotizacion_coordinador más abajo).
    """
    consecutivo_zona, _ = ConsecutivoZona.objects.select_for_update().get_or_create(
        zona=zona
    )
    consecutivo_zona.ultimo_numero += 1
    consecutivo_zona.save(update_fields=["ultimo_numero", "actualizado_en"])
    return f"{zona.prefijo}{consecutivo_zona.ultimo_numero}"


@transaction.atomic
def aprobar_cotizacion_coordinador(
    *,
    cotizacion: Cotizacion,
    coordinador,
    zona: Zona,
    cuenta_contable: CuentaContable,
    centro_costo: CentroCosto,
) -> OrdenServicio:
    """
    Punto único de entrada para la aprobación del Coordinador.

    Efectos (todo o nada, gracias a @transaction.atomic):
      1. Valida rol y estado.
      2. Genera el consecutivo oficial (bloqueando la zona).
      3. Crea la OrdenServicio, con encargado = coordinador que aprueba.
      4. Actualiza el estado de la Cotización.

    Si cualquier paso falla, no queda ni consecutivo "quemado" ni
    orden a medio crear.
    """
    if coordinador.rol != Rol.COORDINADOR and not coordinador.es_administrador():
        raise PermissionDenied("Solo un Coordinador puede aprobar la cotización.")

    if cotizacion.estado != EstadoCotizacion.PENDIENTE_COORDINADOR:
        raise ValidationError(
            "La cotización debe estar en estado PENDIENTE_COORDINADOR para "
            f"poder aprobarse (estado actual: {cotizacion.estado})."
        )

    if hasattr(cotizacion, "orden"):
        raise ValidationError("Esta cotización ya tiene una Orden de Servicio asociada.")

    consecutivo = generar_consecutivo(zona)

    subtotal = cotizacion.valor_total
    iva = (subtotal * Decimal("0.19")).quantize(Decimal("0.01"))
    total = subtotal + iva

    orden = OrdenServicio.objects.create(
        cotizacion=cotizacion,
        zona=zona,
        consecutivo=consecutivo,
        cuenta_contable=cuenta_contable,
        centro_costo=centro_costo,
        encargado=coordinador,
        estado=EstadoCotizacion.PENDIENTE_JEFE,
        subtotal=subtotal,
        iva=iva,
        total=total,
        creado_por=coordinador,
    )

    cotizacion.estado = EstadoCotizacion.APROBADA_COORDINADOR
    cotizacion.save(update_fields=["estado", "actualizado_en"])

    # TODO(auditoria): registrar HistorialEvento (app `auditoria`).
    # TODO(notificaciones): encolar correo de Orden generada (Celery).

    return orden


@transaction.atomic
def aprobar_orden_jefe(*, orden: OrdenServicio, jefe) -> OrdenServicio:
    if jefe.rol != Rol.JEFE and not jefe.es_administrador():
        raise PermissionDenied("Solo un Jefe puede dar la aprobación definitiva.")

    if orden.estado != EstadoCotizacion.PENDIENTE_JEFE:
        raise ValidationError(
            f"La orden debe estar PENDIENTE_JEFE (estado actual: {orden.estado})."
        )

    from django.utils import timezone

    orden.estado = EstadoCotizacion.APROBADA
    orden.fecha_aprobacion_jefe = timezone.now()
    orden.save(update_fields=["estado", "fecha_aprobacion_jefe", "actualizado_en"])

    orden.cotizacion.estado = EstadoCotizacion.APROBADA
    orden.cotizacion.save(update_fields=["estado", "actualizado_en"])

    return orden


@transaction.atomic
def rechazar_orden_jefe(*, orden: OrdenServicio, jefe, motivo: str) -> OrdenServicio:
    if jefe.rol != Rol.JEFE and not jefe.es_administrador():
        raise PermissionDenied("Solo un Jefe puede rechazar la orden.")
    if orden.estado != EstadoCotizacion.PENDIENTE_JEFE:
        raise ValidationError(
            f"La orden debe estar PENDIENTE_JEFE (estado actual: {orden.estado})."
        )

    orden.estado = EstadoCotizacion.RECHAZADA_JEFE
    orden.observaciones = (orden.observaciones + "\n" if orden.observaciones else "") + f"[Rechazada] {motivo}"
    orden.save(update_fields=["estado", "observaciones", "actualizado_en"])

    orden.cotizacion.estado = EstadoCotizacion.RECHAZADA_JEFE
    orden.cotizacion.save(update_fields=["estado", "actualizado_en"])
    return orden


def devolver_cotizacion(*, cotizacion: Cotizacion, coordinador, motivo: str) -> Cotizacion:
    """Devuelve al contratista SIN generar consecutivo (regla clave)."""
    if cotizacion.estado != EstadoCotizacion.PENDIENTE_COORDINADOR:
        raise ValidationError("Solo se puede devolver una cotización pendiente de coordinador.")

    cotizacion.estado = EstadoCotizacion.DEVUELTA
    cotizacion.observaciones = (cotizacion.observaciones + "\n" if cotizacion.observaciones else "") + (
        f"[Devuelta] {motivo}"
    )
    cotizacion.save(update_fields=["estado", "observaciones", "actualizado_en"])
    return cotizacion
