from django import forms
from django.forms import modelformset_factory

from cotizaciones.models import ItemCotizacion
from negocios.models import CentroCosto, CuentaContable


class AprobarCotizacionForm(forms.Form):
    """
    La Zona NO se pide aquí: se deriva automáticamente del Negocio del
    Radicado, para que el coordinador nunca pueda equivocarse de
    secuencia de consecutivo.
    """
    cuenta_contable = forms.ModelChoiceField(
        queryset=CuentaContable.objects.all(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    centro_costo = forms.ModelChoiceField(
        queryset=CentroCosto.objects.all(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )


class MotivoForm(forms.Form):
    motivo = forms.CharField(
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        label="Motivo",
    )


ItemCuentaContableFormSet = modelformset_factory(
    ItemCotizacion,
    fields=("cuenta_contable",),
    extra=0,
    widgets={
        "cuenta_contable": forms.Select(attrs={"class": "form-select form-select-sm"}),
    },
)
