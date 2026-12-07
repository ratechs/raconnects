"""CSV import / export. Import validates every row through the module's ModelForm, so it
applies exactly the same rules as the UI. Header names are matched against field names,
verbose names and a small table of Suite DJexport aliases."""
import csv
import io
import pdb

from django.contrib.auth import get_user_model
from django.db import models

from .forms import form_class

User = get_user_model()
MAX_ROWS = 5000
MAX_EXPORT_ROWS = 20000

# Suite DJexport header (normalised) -> our field name
ALIASES = {
    "email_address": "email", "email1": "email", "primary_email": "email",
    "office_phone": "phone_work", "phone_office": "phone_work", "mobile": "phone_mobile",
    "billing_address_street": "billing_street", "billing_address_city": "billing_city",
    "billing_address_state": "billing_state", "billing_address_postalcode": "billing_postal",
    "billing_address_country": "billing_country", "primary_address_city": "mailing_city",
    "primary_address_country": "mailing_country",
    "date_closed": "expected_close", "sales_stage": "stage", "opportunity_type": "opp_type",
    "name": "name", "subject": "name", "assigned_user_name": "assigned_to", "assigned_to_name": "assigned_to",
    "type": "account_type", "annual_revenue": "annual_revenue", "account_description": "description",
}


def _norm(header):
    return (header or "").strip().lower().replace(" ", "_").replace("-", "_")


def _resolve_fk(field, text):
    rel = field.related_model
    if rel is User:
        user = User.objects.filter(username__iexact=text).first()
        return str(user.pk) if user else None
    for lookup in ("name", "last_name"):
        if any(f.name == lookup for f in rel._meta.get_fields()):
            obj = rel.objects.filter(**{f"{lookup}__iexact": text}).first()
            if obj:
                return str(obj.pk)
    return None


def _column_map(module, headers, form_fields):
    by_label = {_norm(str(module.model._meta.get_field(n).verbose_name)): n for n in form_fields}
    mapping = {}
    for header in headers:
        key = _norm(header)
        key = ALIASES.get(key, key)
        if key == "account_name":
            key = "account" if "account" in form_fields else "company"
        target = key if key in form_fields else by_label.get(key)
        if target:
            mapping[header] = target
    return mapping


def import_csv(module, text, user):
    """Returns (created_count, [error strings])."""
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        return 0, ["The file has no header row."]
    form_cls = form_class(module)
    mapping = _column_map(module, reader.fieldnames, form_cls.base_fields)
    if not mapping:
        return 0, ["No column headers matched this module's fields."]
    created, errors = 0, []
    for line_no, row in enumerate(reader, start=2):
        if line_no - 1 > MAX_ROWS:
            errors.append(f"Stopped after {MAX_ROWS} rows.")
            break
        data = {}
        for header, name in mapping.items():
            value = (row.get(header) or "").strip()
            if not value:
                continue
            model_field = module.model._meta.get_field(name)
            if model_field.is_relation:
                value = _resolve_fk(model_field, value)
                if value is None:
                    continue
            elif isinstance(model_field, models.BooleanField):
                value = "true" if value.lower() in ("1", "true", "yes", "y") else ""
            data[name] = value
        form = form_cls(data)
        if form.is_valid():
            record = form.save(commit=False)
            record.created_by = user
            if not record.assigned_to_id:
                record.assigned_to = user
            record.save()
            created += 1
        else:
            detail = "; ".join(f"{k}: {', '.join(v)}" for k, v in form.errors.items())
            errors.append(f"Row {line_no}: {detail}")
        if len(errors) >= 25:
            errors.append("Too many errors; stopping.")
            break
    return created, errors


def _safe(value):
    """Neutralise spreadsheet formula injection."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def export_rows(module, objs):
    names = [n for n in module.form if n not in ("parent_module", "parent_id") and n != "file"]
    model = module.model
    header = [str(model._meta.get_field(n).verbose_name).title() for n in names] + ["Created"]
    rows = [header]
    for obj in objs:
        row = []
        for n in names:
            fld = model._meta.get_field(n)
            val = getattr(obj, n)
            if fld.is_relation and val is not None:
                val = getattr(val, "username", None) or str(val)
            row.append(_safe(val))
        row.append(obj.created_at.isoformat() if obj.created_at else "")
        rows.append(row)
    return rows
