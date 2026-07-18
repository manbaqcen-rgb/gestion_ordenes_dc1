from django import forms
from django.forms import inlineformset_factory

from .models import Cotizacion, ItemCotizacion


class CotizacionForm(forms.ModelForm):
    class Meta:
        model = Cotizacion
        fields = ["radicado", "tipo", "descripcion", "diagnostico", "observaciones"]
        widgets = {
            "radicado": forms.Select(attrs={"class": "form-select"}),
            "tipo": forms.Select(attrs={"class": "form-select"}),
            "descripcion": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "diagnostico": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "observaciones": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }


class ItemCotizacionForm(forms.ModelForm):
    class Meta:
        model = ItemCotizacion
        # cuenta_contable NO va aquí a propósito: es información contable
        # interna que asigna el Coordinador al revisar (ver
        # ordenes/forms.py::ItemCuentaContableFormSet), no el Contratista.
        fields = ["descripcion", "cantidad", "unidad", "valor_unitario"]
        widgets = {
            "descripcion": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "Descripción del ítem"}),
            "cantidad": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.01"}),
            "unidad": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "UND, HR, KG..."}),
            "valor_unitario": forms.NumberInput(attrs={"class": "form-control form-control-sm", "step": "0.01"}),
        }


ItemCotizacionFormSet = inlineformset_factory(
    Cotizacion,
    ItemCotizacion,
    form=ItemCotizacionForm,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True,
)
