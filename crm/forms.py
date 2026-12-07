from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.forms import inlineformset_factory, modelform_factory

from .models import Quote, QuoteLine

User = get_user_model()

DATETIME_FORMATS = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"]


def user_label(user):
    return user.get_full_name() or user.username


class StyledModelForm(forms.ModelForm):
    """ModelForm that applies the UI's CSS classes and HTML5 widgets to every field."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, f in self.fields.items():
            if name in ("parent_module", "parent_id"):
                f.widget = forms.HiddenInput()
                continue
            if isinstance(f, forms.DateTimeField):
                f.widget = forms.DateTimeInput(attrs={"type": "datetime-local", "class": "input"},
                                               format="%Y-%m-%dT%H:%M")
                f.input_formats = DATETIME_FORMATS
            elif isinstance(f, forms.DateField):
                f.widget = forms.DateInput(attrs={"type": "date", "class": "input"}, format="%Y-%m-%d")
            elif isinstance(f, forms.BooleanField):
                f.widget.attrs["class"] = "check"
            elif isinstance(f.widget, forms.Textarea):
                f.widget.attrs.update({"class": "input", "rows": 4})
            elif isinstance(f.widget, forms.Select):
                f.widget.attrs["class"] = "input"
            else:
                f.widget.attrs["class"] = "input"
            f.widget.is_required = f.required
        if "assigned_to" in self.fields:
            fld = self.fields["assigned_to"]
            fld.queryset = User.objects.filter(is_active=True).order_by("username")
            fld.label_from_instance = user_label
            fld.empty_label = "Unassigned"

    def clean(self):
        cleaned = super().clean()
        limit = settings.CRM_MAX_UPLOAD_MB * 1024 * 1024
        for upload in self.files.values():
            if upload.size > limit:
                raise ValidationError(f"Files are limited to {settings.CRM_MAX_UPLOAD_MB} MB.")
        return cleaned


_FORM_CACHE = {}


def form_class(module):
    if module.key not in _FORM_CACHE:
        _FORM_CACHE[module.key] = modelform_factory(module.model, form=StyledModelForm, fields=module.form)
    return _FORM_CACHE[module.key]


class QuoteLineForm(forms.ModelForm):
    class Meta:
        model = QuoteLine
        fields = ["product", "name", "quantity", "unit_price"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, f in self.fields.items():
            f.widget.attrs["class"] = "input"
        self.fields["product"].empty_label = "— custom item —"

    def clean(self):
        cleaned = super().clean()
        product = cleaned.get("product")
        if product:
            if not cleaned.get("name"):
                cleaned["name"] = product.name
            if not cleaned.get("unit_price"):
                cleaned["unit_price"] = product.price
        if not cleaned.get("name") and not cleaned.get("DELETE") and self.has_changed():
            raise ValidationError("Give the line an item name or pick a product.")
        return cleaned


QuoteLineFormSet = inlineformset_factory(
    Quote, QuoteLine, form=QuoteLineForm, fields=["product", "name", "quantity", "unit_price"],
    extra=2, can_delete=True,
)
