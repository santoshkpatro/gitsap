from django import forms
from django.forms.boundfield import BoundField


class BootstrapBoundField(BoundField):
    """Adds Bootstrap's is-invalid class to a field's widget when the field has errors."""

    def build_widget_attrs(self, attrs, widget=None):
        attrs = super().build_widget_attrs(attrs, widget)
        if self.errors:
            widget = widget or self.field.widget
            classes = attrs.get("class", widget.attrs.get("class", ""))
            attrs["class"] = f"{classes} is-invalid".strip()
        return attrs


class Form(forms.Form):
    """Base form for gitsap: fields render with Bootstrap's error styling."""

    bound_field_class = BootstrapBoundField


class ModelForm(forms.ModelForm):
    """Base model form for gitsap: fields render with Bootstrap's error styling."""

    bound_field_class = BootstrapBoundField
