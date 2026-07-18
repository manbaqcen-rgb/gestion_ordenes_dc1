from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.generic import DetailView, ListView

from core.choices import EstadoCotizacion, Rol
from core.mixins import RolRequeridoMixin

from .forms import CotizacionForm, ItemCotizacionFormSet
from .models import Cotizacion


class MisCotizacionesListView(RolRequeridoMixin, ListView):
    """
    El Contratista solo ve SUS propias cotizaciones (las de su
    Proveedor). Nunca ve información de otros proveedores.
    """
    roles_permitidos = [Rol.CONTRATISTA]
    model = Cotizacion
    template_name = "cotizaciones/mis_cotizaciones.html"
    context_object_name = "cotizaciones"
    paginate_by = 20

    def get_queryset(self):
        proveedor = self.request.user.proveedor
        if not proveedor:
            return Cotizacion.objects.none()
        return (
            Cotizacion.objects.filter(proveedor=proveedor)
            .select_related("radicado", "proveedor")
            .order_by("-creado_en")
        )


class CotizacionDetailView(LoginRequiredMixin, DetailView):
    model = Cotizacion
    template_name = "cotizaciones/detalle.html"
    context_object_name = "cotizacion"

    def get_queryset(self):
        qs = Cotizacion.objects.select_related("radicado", "proveedor").prefetch_related("items")
        user = self.request.user
        # Un contratista solo puede ver el detalle de sus propias
        # cotizaciones, nunca las de otro proveedor.
        if user.rol == Rol.CONTRATISTA:
            return qs.filter(proveedor=user.proveedor)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["puede_editar"] = (
            self.request.user.rol == Rol.CONTRATISTA
            and self.object.estado in (EstadoCotizacion.BORRADOR, EstadoCotizacion.DEVUELTA)
            and self.object.proveedor_id == getattr(self.request.user, "proveedor_id", None)
        )
        return ctx


def _render_form(request, form, formset, cotizacion=None):
    return render(
        request,
        "cotizaciones/form.html",
        {"form": form, "formset": formset, "cotizacion": cotizacion},
    )


def crear_cotizacion(request):
    """
    El Contratista crea la cotización en estado BORRADOR. Puede
    seguir editándola libremente mientras no la envíe: el consecutivo
    todavía ni siquiera es un concepto que exista en este punto del
    flujo.
    """
    if request.user.rol != Rol.CONTRATISTA:
        raise PermissionDenied("Solo un Contratista puede crear cotizaciones.")
    if not request.user.proveedor:
        messages.error(request, "Tu usuario no tiene un Proveedor asociado. Contacta al administrador.")
        return redirect("cotizaciones:mis_cotizaciones")

    if request.method == "POST":
        form = CotizacionForm(request.POST)
        cotizacion_temp = Cotizacion(proveedor=request.user.proveedor)
        formset = ItemCotizacionFormSet(request.POST, instance=cotizacion_temp)
        if form.is_valid() and formset.is_valid():
            cotizacion = form.save(commit=False)
            cotizacion.proveedor = request.user.proveedor
            cotizacion.creado_por = request.user
            cotizacion.estado = EstadoCotizacion.BORRADOR
            cotizacion.save()
            formset.instance = cotizacion
            formset.save()
            messages.success(request, "Cotización guardada como borrador.")
            return redirect("cotizaciones:detalle", pk=cotizacion.pk)
        return _render_form(request, form, formset)

    form = CotizacionForm()
    formset = ItemCotizacionFormSet(instance=Cotizacion())
    return _render_form(request, form, formset)


def editar_cotizacion(request, pk):
    cotizacion = get_object_or_404(Cotizacion, pk=pk, proveedor=request.user.proveedor)
    if cotizacion.estado not in (EstadoCotizacion.BORRADOR, EstadoCotizacion.DEVUELTA):
        messages.error(request, "Esta cotización ya no se puede editar en su estado actual.")
        return redirect("cotizaciones:detalle", pk=pk)

    if request.method == "POST":
        form = CotizacionForm(request.POST, instance=cotizacion)
        formset = ItemCotizacionFormSet(request.POST, instance=cotizacion)
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            messages.success(request, "Cotización actualizada.")
            return redirect("cotizaciones:detalle", pk=cotizacion.pk)
        return _render_form(request, form, formset, cotizacion)

    form = CotizacionForm(instance=cotizacion)
    formset = ItemCotizacionFormSet(instance=cotizacion)
    return _render_form(request, form, formset, cotizacion)


def agregar_fila_item(request):
    """
    Endpoint HTMX: recibe el estado actual del formset (todos los
    valores ya diligenciados, vía hx-include del formulario completo),
    incrementa TOTAL_FORMS en 1 y devuelve solo el fragmento de la
    tabla de ítems ya con la fila nueva vacía, sin perder lo que el
    usuario ya había escrito en las filas anteriores.
    """
    cotizacion_id = request.POST.get("cotizacion_id")
    instance = get_object_or_404(Cotizacion, pk=cotizacion_id) if cotizacion_id else Cotizacion()

    data = request.POST.copy()
    total_key = f"{ItemCotizacionFormSet().prefix}-TOTAL_FORMS"
    total = int(data.get(total_key, 1))
    data[total_key] = str(total + 1)

    formset = ItemCotizacionFormSet(data, instance=instance)
    return render(request, "cotizaciones/_items_formset.html", {"formset": formset})


def enviar_cotizacion(request, pk):
    """Contratista envía: BORRADOR -> PENDIENTE_COORDINADOR. Sigue sin existir consecutivo."""
    if request.method != "POST":
        raise PermissionDenied
    cotizacion = get_object_or_404(Cotizacion, pk=pk, proveedor=request.user.proveedor)
    if cotizacion.estado not in (EstadoCotizacion.BORRADOR, EstadoCotizacion.DEVUELTA):
        messages.error(request, "La cotización ya fue enviada.")
        return redirect("cotizaciones:detalle", pk=pk)
    if not cotizacion.items.exists():
        messages.error(request, "Agrega al menos un ítem antes de enviar.")
        return redirect("cotizaciones:detalle", pk=pk)

    cotizacion.estado = EstadoCotizacion.PENDIENTE_COORDINADOR
    cotizacion.fecha_envio = timezone.now()
    cotizacion.save(update_fields=["estado", "fecha_envio", "actualizado_en"])
    messages.success(request, "Cotización enviada al Coordinador para revisión.")
    return redirect("cotizaciones:detalle", pk=pk)
