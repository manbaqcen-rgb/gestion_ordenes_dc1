from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import ListView

from core.choices import EstadoCotizacion, Rol
from core.mixins import RolRequeridoMixin
from cotizaciones.models import Cotizacion

from .forms import AprobarCotizacionForm, ItemCuentaContableFormSet, MotivoForm
from .models import OrdenServicio
from .services import (
    aprobar_cotizacion_coordinador,
    aprobar_orden_jefe,
    devolver_cotizacion,
    rechazar_orden_jefe,
)


def _zonas_del_usuario(user):
    """Admin ve todas las zonas; Coordinador/Jefe solo las suyas."""
    if user.es_administrador():
        return None
    return list(user.zonas.values_list("id", flat=True))


class BandejaCoordinadorListView(RolRequeridoMixin, ListView):
    roles_permitidos = [Rol.COORDINADOR]
    model = Cotizacion
    template_name = "ordenes/bandeja_coordinador.html"
    context_object_name = "cotizaciones"

    def get_queryset(self):
        qs = (
            Cotizacion.objects.filter(estado=EstadoCotizacion.PENDIENTE_COORDINADOR)
            .select_related("radicado__negocio__zona", "proveedor")
            .order_by("fecha_envio")
        )
        zonas = _zonas_del_usuario(self.request.user)
        if zonas is not None:
            qs = qs.filter(radicado__negocio__zona_id__in=zonas)
        return qs


def revisar_cotizacion_coordinador(request, pk):
    if request.user.rol != Rol.COORDINADOR and not request.user.es_administrador():
        raise PermissionDenied
    cotizacion = get_object_or_404(
        Cotizacion.objects.select_related("radicado__negocio__zona", "proveedor"), pk=pk
    )
    if cotizacion.estado != EstadoCotizacion.PENDIENTE_COORDINADOR:
        messages.info(request, "Esta cotización ya fue revisada.")
        return redirect("ordenes:bandeja_coordinador")

    zona = cotizacion.radicado.negocio.zona
    items_qs = cotizacion.items.all().order_by("id")
    aprobar_form = AprobarCotizacionForm()
    devolver_form = MotivoForm()
    items_formset = ItemCuentaContableFormSet(queryset=items_qs, prefix="items_cuenta")

    if request.method == "POST":
        accion = request.POST.get("accion")
        if accion == "aprobar":
            aprobar_form = AprobarCotizacionForm(request.POST)
            items_formset = ItemCuentaContableFormSet(
                request.POST, queryset=items_qs, prefix="items_cuenta"
            )
            if aprobar_form.is_valid() and items_formset.is_valid():
                items_formset.save()
                try:
                    orden = aprobar_cotizacion_coordinador(
                        cotizacion=cotizacion,
                        coordinador=request.user,
                        zona=zona,
                        cuenta_contable=aprobar_form.cleaned_data["cuenta_contable"],
                        centro_costo=aprobar_form.cleaned_data["centro_costo"],
                    )
                    messages.success(request, f"Orden generada: {orden.consecutivo}. Pasó a revisión del Jefe.")
                    return redirect("ordenes:bandeja_coordinador")
                except ValidationError as e:
                    messages.error(request, "; ".join(e.messages))
        elif accion == "devolver":
            devolver_form = MotivoForm(request.POST)
            if devolver_form.is_valid():
                devolver_cotizacion(
                    cotizacion=cotizacion, coordinador=request.user,
                    motivo=devolver_form.cleaned_data["motivo"],
                )
                messages.success(request, "Cotización devuelta al proveedor.")
                return redirect("ordenes:bandeja_coordinador")

    return render(
        request,
        "ordenes/revisar_coordinador.html",
        {
            "cotizacion": cotizacion, "zona": zona,
            "aprobar_form": aprobar_form, "devolver_form": devolver_form,
            "items_formset": items_formset,
        },
    )


class BandejaJefeListView(RolRequeridoMixin, ListView):
    roles_permitidos = [Rol.JEFE]
    model = OrdenServicio
    template_name = "ordenes/bandeja_jefe.html"
    context_object_name = "ordenes"

    def get_queryset(self):
        qs = (
            OrdenServicio.objects.filter(estado=EstadoCotizacion.PENDIENTE_JEFE)
            .select_related("cotizacion__radicado", "cotizacion__proveedor", "zona", "encargado")
            .order_by("fecha_generacion")
        )
        zonas = _zonas_del_usuario(self.request.user)
        if zonas is not None:
            qs = qs.filter(zona_id__in=zonas)
        return qs


def revisar_orden_jefe(request, pk):
    if request.user.rol != Rol.JEFE and not request.user.es_administrador():
        raise PermissionDenied
    orden = get_object_or_404(
        OrdenServicio.objects.select_related("cotizacion__radicado", "cotizacion__proveedor", "zona"),
        pk=pk,
    )
    if orden.estado != EstadoCotizacion.PENDIENTE_JEFE:
        messages.info(request, "Esta orden ya fue revisada.")
        return redirect("ordenes:bandeja_jefe")

    motivo_form = MotivoForm()
    if request.method == "POST":
        accion = request.POST.get("accion")
        if accion == "aprobar":
            aprobar_orden_jefe(orden=orden, jefe=request.user)
            messages.success(request, f"Orden {orden.consecutivo} aprobada definitivamente.")
            return redirect("ordenes:bandeja_jefe")
        elif accion == "rechazar":
            motivo_form = MotivoForm(request.POST)
            if motivo_form.is_valid():
                rechazar_orden_jefe(orden=orden, jefe=request.user, motivo=motivo_form.cleaned_data["motivo"])
                messages.success(request, f"Orden {orden.consecutivo} rechazada.")
                return redirect("ordenes:bandeja_jefe")

    return render(request, "ordenes/revisar_jefe.html", {"orden": orden, "motivo_form": motivo_form})


from django.contrib.auth.decorators import login_required
from django.http import HttpResponse

from .pdf import generar_pdf_orden


def _puede_ver_orden(user, orden):
    if user.es_administrador():
        return True
    if user.rol == Rol.CONTRATISTA:
        return orden.cotizacion.proveedor_id == user.proveedor_id
    if user.rol in (Rol.COORDINADOR, Rol.JEFE):
        return user.zonas.filter(id=orden.zona_id).exists()
    return False


@login_required
def descargar_pdf_orden(request, pk):
    orden = get_object_or_404(
        OrdenServicio.objects.select_related(
            "cotizacion__proveedor", "cotizacion__radicado__negocio__ciudad",
            "cotizacion__radicado__equipo__sistema", "zona", "encargado", "cuenta_contable", "centro_costo",
        ),
        pk=pk,
    )
    if not _puede_ver_orden(request.user, orden):
        raise PermissionDenied("No tienes acceso al PDF de esta Orden.")

    try:
        pdf_bytes = generar_pdf_orden(orden)
    except RuntimeError as e:
        return HttpResponse(str(e), content_type="text/plain; charset=utf-8", status=503)

    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="OrdenServicio_{orden.consecutivo}.pdf"'
    return response


class ListaOrdenesListView(LoginRequiredMixin, ListView):
    """Vista general de Órdenes emitidas, con alcance según el rol."""
    model = OrdenServicio
    template_name = "ordenes/lista_ordenes.html"
    context_object_name = "ordenes"
    paginate_by = 30

    def get_queryset(self):
        qs = (
            OrdenServicio.objects.exclude(consecutivo__isnull=True)
            .select_related("cotizacion__radicado", "cotizacion__proveedor", "zona", "encargado")
            .order_by("-fecha_generacion")
        )
        user = self.request.user
        if user.rol == Rol.CONTRATISTA:
            qs = qs.filter(cotizacion__proveedor=user.proveedor)
        elif not user.es_administrador():
            zonas = _zonas_del_usuario(user)
            if zonas is not None:
                qs = qs.filter(zona_id__in=zonas)
        return qs
