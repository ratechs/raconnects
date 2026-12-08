import calendar as pycal
import csv
import os
import json
import copy
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from bson.errors import InvalidId
from django.conf import settings
from django import forms
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm, UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .permissions import get_module_queryset
from django.template.loader import render_to_string
from .notification_service import send_push_notification
from . import csvio
from .forms import QuoteLineFormSet, form_class
from .models import (Account, Activity, Call, Case, Contact, Lead, Meeting, Opportunity, STAGE_PROBABILITY, Task, NotificationDevice, Profile, ROLES)
from .permissions import can_create, can_delete, can_edit, role_of
from .registry import ACTIVITY_MODULES, MODULES, by_model
import logging
import pdb

logger = logging.getLogger(__name__)

PAGE_SIZE = settings.CRM_PAGE_SIZE
CLOSED_STAGES = ["Closed Won", "Closed Lost"]
CLOSED_CASE = ["Closed", "Rejected", "Duplicate"]
PALETTE = ["#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#14b8a6", "#ec4899", "#64748b"]


# ---------------------------------------------------------------- helpers
def get_obj(mod, pk):
    try:
        return mod.model.objects.get(pk=pk)
    except (mod.model.DoesNotExist, ValidationError, ValueError, TypeError, InvalidId):
        raise Http404(f"{mod.label} not found")


def label_for(model, name):
    f = model._meta.get_field(name)
    return str(f.verbose_name)[:1].upper() + str(f.verbose_name)[1:]


def prefetch_fks(objs, model, names):
    """Resolve foreign keys for a list of objects in one query per relation (avoids N+1)."""
    for name in names:
        try:
            fld = model._meta.get_field(name)
        except Exception:
            continue
        if not (fld.is_relation and fld.many_to_one):
            continue
        ids = {getattr(o, fld.attname) for o in objs if getattr(o, fld.attname)}
        if not ids:
            continue
        found = fld.related_model._default_manager.in_bulk(ids)
        for o in objs:
            target = found.get(getattr(o, fld.attname))
            if target is not None:
                fld.set_cached_value(o, target)


def filtered_queryset(request, mod):
    qs = get_module_queryset(request, mod)
    q = request.GET.get("q", "").strip()
    if q and mod.search:
        cond = Q()
        for name in mod.search:
            cond |= Q(**{f"{name}__icontains": q})
        qs = qs.filter(cond)
    for name in mod.filters:
        value = request.GET.get(name)
        if value:
            qs = qs.filter(**{name: value})
    if request.GET.get("mine") == "1":
        qs = qs.filter(assigned_to=request.user)
    sortable = _sortable(mod)
    sort = request.GET.get("sort")
    if sort in sortable:
        qs = qs.order_by(("-" if request.GET.get("dir") == "desc" else "") + sort)
    else:
        qs = qs.order_by(mod.order)
    return qs


def _sortable(mod):
    names = [mod.name_field] + list(mod.columns)
    return {n for n in names if not mod.model._meta.get_field(n).is_relation}


def build_headers(request, mod):
    cur, direction = request.GET.get("sort"), request.GET.get("dir", "asc")
    sortable = _sortable(mod)
    headers = []
    for name, label in [(mod.name_field, mod.label)] + [(c, label_for(mod.model, c)) for c in mod.columns]:
        h = {"name": name, "label": label, "sortable": name in sortable, "active": cur == name, "dir": direction}
        if h["sortable"]:
            params = request.GET.copy()
            params.pop("page", None)
            params["sort"] = name
            params["dir"] = "desc" if (cur == name and direction == "asc") else "asc"
            h["url"] = "?" + params.urlencode()
        headers.append(h)
    return headers


def build_timeline(mod, obj):
    if not mod.activities:
        return []
    items = []
    for am, when_field in zip(ACTIVITY_MODULES, ("due_date", "start", "start", "created_at")):
        qs = am.model.objects.filter(parent_module=mod.key, parent_id=str(obj.pk)).order_by("-created_at")[:10]
        for a in qs:
            items.append({"module": am, "obj": a, "when": getattr(a, when_field) or a.created_at})
    items.sort(key=lambda i: i["when"], reverse=True)
    return items[:15]


def donut(pairs):
    total = sum(c for _, c in pairs)
    if not total:
        return "", []
    acc, stops, legend = 0, [], []
    for i, (label, count) in enumerate(pairs):
        if not count:
            continue
        start = acc / total * 100
        acc += count
        end = acc / total * 100
        color = PALETTE[i % len(PALETTE)]
        stops.append(f"{color} {start:.2f}% {end:.2f}%")
        legend.append({"label": label, "count": count, "color": color, "pct": round(count / total * 100)})
    return "conic-gradient(" + ", ".join(stops) + ")", legend


# ---------------------------------------------------------------- dashboard
@login_required
def dashboard(request):
    now = timezone.now()
    open_opps = Opportunity.objects.exclude(stage__in=CLOSED_STAGES)
    pipeline_total = open_opps.aggregate(t=Sum("amount"))["t"] or Decimal("0")
    won_total = Opportunity.objects.filter(stage="Closed Won").aggregate(t=Sum("amount"))["t"] or Decimal("0")

    funnel, biggest = [], Decimal("0")
    for stage in [s for s, _ in Opportunity._meta.get_field("stage").choices if s not in CLOSED_STAGES]:
        qs = Opportunity.objects.filter(stage=stage)
        amount = qs.aggregate(t=Sum("amount"))["t"] or Decimal("0")
        funnel.append({"stage": stage, "count": qs.count(), "amount": amount})
        biggest = max(biggest, amount)
    for row in funnel:
        row["pct"] = int(row["amount"] / biggest * 100) if biggest else 0

    sources = [(s, Lead.objects.filter(lead_source=s).count()) for s, _ in Lead._meta.get_field("lead_source").choices]
    sources = sorted([p for p in sources if p[1]], key=lambda p: -p[1])[:8]
    donut_css, donut_legend = donut(sources)

    months, peak = [], Decimal("0")
    cursor = date.today().replace(day=1)
    starts = []
    for _ in range(6):
        starts.append(cursor)
        cursor = (cursor - timedelta(days=1)).replace(day=1)
    for start in reversed(starts):
        end = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
        amt = Opportunity.objects.filter(stage="Closed Won", expected_close__gte=start,
                                         expected_close__lt=end).aggregate(t=Sum("amount"))["t"] or Decimal("0")
        months.append({"label": start.strftime("%b"), "amount": amt})
        peak = max(peak, amt)
    for row in months:
        row["pct"] = int(row["amount"] / peak * 100) if peak else 0

    priorities = []
    for p, _ in Case._meta.get_field("priority").choices:
        priorities.append({"label": p, "count": Case.objects.filter(priority=p).exclude(status__in=CLOSED_CASE).count()})
    top = max([p["count"] for p in priorities] + [1])
    for p in priorities:
        p["pct"] = int(p["count"] / top * 100)

    my_tasks = list(Task.objects.filter(assigned_to=request.user).exclude(status="Completed").order_by("due_date")[:6])
    meetings = list(Meeting.objects.filter(start__gte=now, status="Planned").order_by("start")[:5])
    calls = list(Call.objects.filter(start__gte=now, status="Planned").order_by("start")[:5])
    recent_leads = list(Lead.objects.order_by("-created_at")[:6])
    recent_cases = list(Case.objects.exclude(status__in=CLOSED_CASE).order_by("-created_at")[:6])
    prefetch_fks(recent_cases, Case, ["account"])
    prefetch_fks(recent_leads, Lead, ["assigned_to"])

    return render(request, "crm/dashboard.html", {
        "kpis": [
            {"label": "Open pipeline", "value": pipeline_total, "money": True, "sub": f"{open_opps.count()} open deals"},
            {"label": "Closed won", "value": won_total, "money": True,
             "sub": f"{Opportunity.objects.filter(stage='Closed Won').count()} deals"},
            {"label": "New leads · 30 days", "value": Lead.objects.filter(created_at__gte=now - timedelta(days=30)).count(),
             "sub": f"{Lead.objects.count()} total leads"},
            {"label": "Open cases", "value": Case.objects.exclude(status__in=CLOSED_CASE).count(),
             "sub": f"{Account.objects.count()} accounts · {Contact.objects.count()} contacts"},
        ],
        "funnel": funnel, "months": months, "priorities": priorities,
        "donut_css": donut_css, "donut_legend": donut_legend,
        "my_tasks": my_tasks, "meetings": meetings, "calls": calls,
        "recent_leads": recent_leads, "recent_cases": recent_cases, "now": now,
    })


# ------------------------------------------------------------- CRM administration
def _require_crm_admin(request):
    """Raise 403 unless the authenticated user has the CRM administrator role."""
    if not request.user.is_authenticated or role_of(request.user) != "admin":
        raise PermissionDenied("CRM administrator access is required.")


@login_required
def crm_admin_dashboard(request):
    """Small, database-backed administration dashboard; no schema changes required."""
    _require_crm_admin(request)
    now = timezone.now()
    query = request.GET.get("q", "").strip()[:100]
    users = User.objects.all().order_by("-date_joined")
    if query:
        users = users.filter(
            Q(username__icontains=query)
            | Q(email__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
        )
    page = Paginator(users, 20).get_page(request.GET.get("page"))
    user_rows = list(page.object_list)
    profiles = {str(profile.user_id): profile for profile in Profile.objects.filter(user_id__in=[u.pk for u in user_rows])}
    rows = [{
        "user": user,
        "role": profiles.get(str(user.pk)).get_role_display() if profiles.get(str(user.pk)) else "Sales user",
        "role_value": profiles.get(str(user.pk)).role if profiles.get(str(user.pk)) else "user",
    } for user in user_rows]
    context = {
        "total_users": User.objects.count(),
        "active_users": User.objects.filter(is_active=True).count(),
        "inactive_users": User.objects.filter(is_active=False).count(),
        "new_users": User.objects.filter(date_joined__gte=now - timedelta(days=30)).count(),
        "user_rows": rows,
        "page_obj": page,
        "query": query,
        "role_options": ROLES,
    }
    return render(request, "crm/admin_dashboard.html", context)


@login_required
def crm_admin_create_user(request):
    """Administrator-created accounts avoid exposing unrestricted public sign-up."""
    _require_crm_admin(request)
    form = UserCreationForm(request.POST or None)
    for field in form.fields.values():
        field.widget.attrs["class"] = "input"
    if request.method == "POST" and form.is_valid():
        new_user = form.save()
        Profile.objects.get_or_create(user=new_user, defaults={"role": "user"})
        logger.info("CRM user created actor_id=%s target_id=%s", request.user.pk, new_user.pk)
        messages.success(request, "User account created successfully.")
        return redirect("crm_admin_dashboard")
    return render(request, "crm/admin_user_form.html", {"form": form})


@login_required
@require_POST
def crm_admin_update_role(request, user_id):
    """Only a Django superuser may grant or revoke CRM roles."""
    _require_crm_admin(request)
    if not request.user.is_superuser:
        raise PermissionDenied("Only a Django superuser can change CRM roles.")
    try:
        target = User.objects.get(pk=user_id)
    except (User.DoesNotExist, ValueError, TypeError):
        raise Http404("User not found")
    if target.pk == request.user.pk or target.is_superuser:
        messages.error(request, "Your own role and superuser accounts are protected.")
        return redirect("crm_admin_dashboard")
    selected_role = request.POST.get("role", "")
    allowed_roles = {value for value, _label in ROLES}
    if selected_role not in allowed_roles:
        messages.error(request, "Select a valid CRM role.")
        return redirect("crm_admin_dashboard")
    profile, _created = Profile.objects.get_or_create(user=target)
    old_role = profile.role
    profile.role = selected_role
    profile.save(update_fields=["role"])
    logger.warning(
        "CRM role changed actor_id=%s target_id=%s previous_role=%s new_role=%s",
        request.user.pk, target.pk, old_role, selected_role,
    )
    messages.success(request, "User role updated.")
    return redirect("crm_admin_dashboard")


@login_required
@require_POST
def crm_admin_toggle_user(request, user_id):
    """Activate/deactivate ordinary accounts without permitting self-lockout or superuser changes."""
    _require_crm_admin(request)
    try:
        target = User.objects.get(pk=user_id)
    except (User.DoesNotExist, ValueError, TypeError):
        raise Http404("User not found")

    if target.pk == request.user.pk:
        messages.error(request, "You cannot deactivate your own account.")
        return redirect("crm_admin_dashboard")
    if target.is_superuser or target.is_staff:
        if not request.user.is_superuser:
            raise PermissionDenied("Only a Django superuser can change staff or superuser accounts.")
    target.is_active = not target.is_active
    target.save(update_fields=["is_active"])
    logger.warning(
        "CRM account status changed actor_id=%s target_id=%s is_active=%s",
        request.user.pk, target.pk, target.is_active,
    )
    messages.success(request, f"Account {'activated' if target.is_active else 'deactivated'} successfully.")
    return redirect("crm_admin_dashboard")


# ---------------------------------------------------------------- list / detail / form
@login_required
def module_list(request, module):
    mod = MODULES[module]

    qs = filtered_queryset(request, mod)
    page = Paginator(qs, PAGE_SIZE).get_page(request.GET.get("page"))

    objs = list(page.object_list)
    prefetch_fks(objs, mod.model, mod.columns)

    params = request.GET.copy()
    params.pop("page", None)

    filters = []
    for name in mod.filters:
        fld = mod.model._meta.get_field(name)
        filters.append({
            "name": name,
            "label": label_for(mod.model, name),
            "choices": fld.choices,
            "current": request.GET.get(name, ""),
        })

    context = {
        "module": mod,
        "page": page,
        "objs": objs,
        "total": page.paginator.count,
        "headers": build_headers(request, mod),
        "columns": mod.columns,
        "filters": filters,
        "q": request.GET.get("q", ""),
        "mine": request.GET.get("mine") == "1",
        "querystring": params.urlencode(),
        "can_create": can_create(request.user),

        # Bulk assignment
        "can_bulk_assign": role_of(request.user) in ("admin", "manager"),
        "assignable_users": User.objects.filter(
            is_active=True
        ).order_by("username"),
    }

    return render(request, "crm/list.html", context)

@login_required
def detail(request, module, pk):
    mod = MODULES[module]
    obj = get_obj(mod, pk)
    groups = [(title, [(label_for(mod.model, n), n) for n in names]) for title, names in mod.groups]
    groups.append(("Record", [(label_for(mod.model, n), n)
                              for n in ("assigned_to", "created_by", "created_at", "updated_at")]))

    related = []
    for title, key, fk in mod.related:
        rmod = MODULES[key]
        items = list(rmod.model.objects.filter(**{fk: obj}).order_by(rmod.order)[:10])
        cols = [c for c in rmod.columns if c != fk][:3]
        prefetch_fks(items, rmod.model, cols)
        related.append({"title": title, "module": rmod, "items": items, "fk": fk, "cols": cols,
                        "labels": [label_for(rmod.model, c) for c in cols]})

    parent = obj.parent if isinstance(obj, Activity) else None
    lines = list(obj.lines.all()) if mod.inline else []
    return render(request, "crm/detail.html", {
        "module": mod, "obj": obj, "groups": groups, "related": related, "timeline": build_timeline(mod, obj),
        "activity_modules": ACTIVITY_MODULES if mod.activities else [],
        "parent": parent, "parent_module": by_model(type(parent)) if parent else None, "lines": lines,
        "can_edit": can_edit(request.user, obj), "can_delete": can_delete(request.user, obj),
        "can_create": can_create(request.user),
    })


def _after_save(mod, rec):
    parent_module = getattr(rec, "parent_module", "")
    parent_id = getattr(rec, "parent_id", "")
    if parent_module in MODULES and parent_id:
        return redirect("detail", module=parent_module, pk=parent_id)
    return redirect("detail", module=mod.key, pk=rec.pk)


@login_required
def record_form(request, module, pk=None):
    mod = MODULES[module]
    obj = get_obj(mod, pk) if pk else None
    if obj is None and not can_create(request.user):
        raise PermissionDenied
    if obj is not None and not can_edit(request.user, obj):
        raise PermissionDenied
    FormCls = form_class(mod)
    formset = None

    if request.method == "POST":
        form = FormCls(request.POST, request.FILES, instance=obj)
        if mod.inline:
            formset = QuoteLineFormSet(request.POST, instance=obj)
        if form.is_valid() and (formset is None or formset.is_valid()):
            rec = form.save(commit=False)
            if obj is None:
                rec.created_by = request.user
                if not rec.assigned_to_id:
                    rec.assigned_to = request.user
            rec.save()
            if formset is not None:
                formset.instance = rec
                formset.save()
                rec.recalculate()
                rec.save()
            messages.success(request, f"{mod.label} saved.")
            return _after_save(mod, rec)
        messages.error(request, "Please fix the highlighted fields.")
    else:
        initial = {k: v for k, v in request.GET.items() if k in FormCls.base_fields}
        if obj is None:
            initial.setdefault("assigned_to", request.user.pk)
        form = FormCls(instance=obj, initial=initial)
        if mod.inline:
            formset = QuoteLineFormSet(instance=obj)

    return render(request, "crm/form.html", {"module": mod, "obj": obj, "form": form, "formset": formset})


@login_required
def delete_view(request, module, pk):
    mod = MODULES[module]
    obj = get_obj(mod, pk)
    if not can_delete(request.user, obj):
        raise PermissionDenied
    if request.method == "POST":
        obj.delete()
        messages.success(request, f"{mod.label} deleted.")
        return redirect("list", module=mod.key)
    return render(request, "crm/confirm_delete.html", {"module": mod, "obj": obj})


# ---------------------------------------------------------------- kanban
@login_required
def kanban(request, module):
    mod = MODULES[module]
    if not mod.kanban:
        raise Http404
    fld = mod.model._meta.get_field(mod.kanban)
    mine = request.GET.get("mine") == "1"
    columns = []
    for value, label in fld.choices:
        if value in mod.kanban_exclude:
            continue
        qs = mod.model.objects.filter(**{mod.kanban: value})
        if mine:
            qs = qs.filter(assigned_to=request.user)
        items = list(qs.order_by("-updated_at")[:50])
        prefetch_fks(items, mod.model, mod.card)
        total = qs.aggregate(t=Sum("amount"))["t"] if hasattr(mod.model, "amount") else None
        columns.append({"value": value, "label": label, "items": items, "count": qs.count(), "total": total})
    return render(request, "crm/kanban.html", {"module": mod, "columns": columns, "mine": mine,
                                               "can_edit_any": can_create(request.user)})



import json

@login_required
@require_POST
def kanban_move(request, module, pk):
    mod = MODULES.get(module)

    if not mod or not mod.kanban:
        raise Http404

    # Check permissions
    obj = get_obj(mod, pk)

    if not can_edit(request.user, obj):
        return JsonResponse({
            "ok": False,
            "error": "You can't edit this record."
        }, status=403)

    # Support both JSON and regular form submissions
    try:
        if request.content_type == "application/json":
            data = json.loads(request.body or "{}")
        else:
            data = request.POST

    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({
            "ok": False,
            "error": "Invalid request data."
        }, status=400)

    value = str(data.get("value", ""))

    # Validate Kanban stage
    fld = mod.model._meta.get_field(mod.kanban)
    valid_choices = dict(fld.choices)

    if value not in valid_choices or value in mod.kanban_exclude:
        return JsonResponse({
            "ok": False,
            "error": "Invalid value."
        }, status=400)

    # Update stage
    setattr(obj, mod.kanban, value)

    # Update opportunity probability automatically
    if mod.key == "opportunities" and value in STAGE_PROBABILITY:
        obj.probability = STAGE_PROBABILITY[value]

    obj.save()

    return JsonResponse({
        "ok": True,
        "message": "Record moved successfully.",
        "id": str(obj.pk),
        "value": value,
        "label": str(valid_choices[value])
    })



# ---------------------------------------------------------------- import / export
@login_required
def export_csv(request, module):
    mod = MODULES[module]
    objs = list(filtered_queryset(request, mod)[:csvio.MAX_EXPORT_ROWS])
    prefetch_fks(objs, mod.model, mod.form)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{mod.key}-{date.today().isoformat()}.csv"'
    response.write("﻿")
    csv.writer(response).writerows(csvio.export_rows(mod, objs))
    return response


@login_required
def import_view(request, module):
    mod = MODULES[module]
    if not mod.importable:
        raise Http404
    if not can_create(request.user):
        raise PermissionDenied
    result = None
    if request.method == "POST":
        upload = request.FILES.get("file")
        if not upload:
            messages.error(request, "Choose a CSV file first.")
        elif upload.size > 5 * 1024 * 1024:
            messages.error(request, "CSV files are limited to 5 MB.")
        else:
            text = upload.read().decode("utf-8-sig", errors="replace")
            created, errors = csvio.import_csv(mod, text, request.user)
            result = {"created": created, "errors": errors}
    fields = [label_for(mod.model, n) for n in mod.form if n not in ("parent_module", "parent_id")]
    return render(request, "crm/import.html", {"module": mod, "result": result, "fields": fields})


# ---------------------------------------------------------------- lead conversion
@login_required
def lead_convert(request, pk):
    mod = MODULES["leads"]
    lead = get_obj(mod, pk)
    if not can_edit(request.user, lead):
        raise PermissionDenied
    if lead.converted:
        messages.info(request, "This lead has already been converted.")
        return redirect("detail", module="leads", pk=lead.pk)

    if request.method == "POST":
        owner = lead.assigned_to or request.user
        account = None
        if lead.company and request.POST.get("create_account"):
            account = (Account.objects.filter(name__iexact=lead.company).first()
                       or Account.objects.create(name=lead.company, website=lead.website, phone=lead.phone_work,
                                                 billing_city=lead.city, billing_country=lead.country,
                                                 created_by=request.user, assigned_to=owner))
        contact = Contact.objects.create(
            salutation=lead.salutation, first_name=lead.first_name, last_name=lead.last_name, title=lead.title,
            department=lead.department, email=lead.email, phone_work=lead.phone_work,
            phone_mobile=lead.phone_mobile, lead_source=lead.lead_source, mailing_city=lead.city,
            mailing_country=lead.country, account=account, description=lead.description,
            created_by=request.user, assigned_to=owner)
        if request.POST.get("create_opportunity"):
            try:
                amount = Decimal(request.POST.get("amount") or "0")
            except InvalidOperation:
                amount = Decimal("0")
            Opportunity.objects.create(
                name=request.POST.get("opp_name") or f"{lead.company or lead.full_name} – Opportunity",
                account=account, contact=contact, amount=amount, stage="Prospecting",
                probability=STAGE_PROBABILITY["Prospecting"], lead_source=lead.lead_source,
                expected_close=date.today() + timedelta(days=30), created_by=request.user, assigned_to=owner)
        lead.status, lead.converted = "Converted", True
        lead.converted_contact, lead.converted_account = contact, account
        lead.save()
        messages.success(request, "Lead converted.")
        return redirect("detail", module="contacts", pk=contact.pk)

    return render(request, "crm/lead_convert.html", {"module": mod, "obj": lead})


# ---------------------------------------------------------------- calendar & search
@login_required
def calendar_view(request):
    today = timezone.localdate()
    try:
        year, month = int(request.GET.get("y", today.year)), int(request.GET.get("m", today.month))
        first = date(year, month, 1)
    except (TypeError, ValueError):
        first = today.replace(day=1)
    year, month = first.year, first.month
    nxt = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
    prev = (first - timedelta(days=1)).replace(day=1)
    tz = timezone.get_current_timezone()
    lo = timezone.make_aware(datetime(first.year, first.month, 1), tz)
    hi = timezone.make_aware(datetime(nxt.year, nxt.month, 1), tz)

    by_day = {}

    def put(kind, mod_key, obj, when):
        if when is None:
            return
        local = timezone.localtime(when)
        by_day.setdefault(local.date(), []).append(
            {"kind": kind, "module": mod_key, "obj": obj, "time": local, "done": getattr(obj, "status", "") in
             ("Held", "Completed")})

    for obj in Meeting.objects.filter(start__gte=lo, start__lt=hi):
        put("meeting", "meetings", obj, obj.start)
    for obj in Call.objects.filter(start__gte=lo, start__lt=hi):
        put("call", "calls", obj, obj.start)
    for obj in Task.objects.filter(due_date__gte=lo, due_date__lt=hi):
        put("task", "tasks", obj, obj.due_date)

    weeks = []
    for week in pycal.Calendar(firstweekday=0).monthdatescalendar(year, month):
        weeks.append([{"date": d, "in_month": d.month == month, "today": d == today,
                       "items": sorted(by_day.get(d, []), key=lambda i: i["time"])} for d in week])
    return render(request, "crm/calendar.html", {
        "weeks": weeks, "title": first.strftime("%B %Y"), "prev": prev, "next": nxt,
        "weekdays": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]})


@login_required
def search(request):
    q = request.GET.get("q", "").strip()
    results, total = [], 0
    if q:
        for mod in MODULES.values():
            if not mod.search:
                continue
            cond = Q()
            for name in mod.search:
                cond |= Q(**{f"{name}__icontains": q})
            hits = list(mod.model.objects.filter(cond).order_by(mod.order)[:6])
            if hits:
                results.append({"module": mod, "hits": hits})
                total += len(hits)
    return render(request, "crm/search.html", {"q": q, "results": results, "total": total})


# ---------------------------------------------------------------- misc
@login_required
def document_download(request, pk):
    doc = get_obj(MODULES["documents"], pk)
    if not doc.file:
        raise Http404
    return FileResponse(doc.file.open("rb"), as_attachment=True, filename=os.path.basename(doc.file.name))


@login_required
def profile(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    for f in form.fields.values():
        f.widget.attrs["class"] = "input"
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Password updated.")
        return redirect("profile")
    return render(request, "crm/profile.html", {"form": form, "role": role_of(request.user)})



# ---------------------------------------------------------------- bulk operations
BULK_MODIFY_EXCLUDED_FIELDS = {
    "id",
    "pk",
    "created_at",
    "updated_at",
    "created_by",
    "converted",
    "converted_contact",
    "converted_account",
    "number",
    "lead_code",
    "subtotal",
    "total",
    # Keep ownership changes in the dedicated bulk-assignment workflow.
    "assigned_to",
}


def _bulk_selected_objects(request, mod, selected_ids):
    """Return selected records only when every ID is accessible and editable."""
    if not selected_ids:
        return [], "Select at least one record."

    # Remove duplicate IDs without changing the user's selection order.
    selected_ids = list(dict.fromkeys(selected_ids))
    try:
        accessible = get_module_queryset(request, mod).filter(pk__in=selected_ids)
        objects = list(accessible)
    except (ValidationError, ValueError, TypeError, InvalidId):
        return [], "One or more selected record IDs are invalid."
    by_id = {str(obj.pk): obj for obj in objects}

    # Reject the complete operation if even one submitted ID is invalid or
    # outside the user's permitted queryset. This prevents partial surprises.
    if len(by_id) != len(selected_ids):
        return [], "One or more selected records are unavailable or you do not have access."

    ordered_objects = [by_id[str(pk)] for pk in selected_ids]
    if any(not can_edit(request.user, obj) for obj in ordered_objects):
        return [], "You do not have permission to edit every selected record."

    return ordered_objects, None


def _bulk_modify_fields(mod):
    """Build editable bulk fields from the module's existing ModelForm."""
    ModelFormClass = form_class(mod)
    allowed_names = set(mod.form or ())
    fields = {}

    for name, field in ModelFormClass.base_fields.items():
        if name not in allowed_names or name in BULK_MODIFY_EXCLUDED_FIELDS:
            continue
        try:
            model_field = mod.model._meta.get_field(name)
        except Exception:
            # Ignore non-model form fields; bulk modification is restricted
            # to actual model fields so values can be saved consistently.
            continue
        if not model_field.editable or model_field.primary_key:
            continue
        if getattr(model_field, "auto_created", False):
            continue
        fields[name] = copy.deepcopy(field)

    return fields


def _bulk_modify_form_class(mod, selected_fields=None):
    """Create a lightweight form containing only selected editable fields."""
    available = _bulk_modify_fields(mod)
    if selected_fields is None:
        chosen = available
    else:
        selected = set(selected_fields)
        chosen = {name: field for name, field in available.items() if name in selected}
    return type("BulkModifyForm", (forms.Form,), chosen), set(available)


@login_required
@require_POST
def bulk_assign(request, module):
    """Assign selected records in any registered module to an active employee."""
    if role_of(request.user) not in ("admin", "manager"):
        messages.error(request, "You don't have permission to assign records.")
        return redirect("list", module=module)

    mod = MODULES.get(module)
    if not mod:
        messages.error(request, "Invalid module.")
        return redirect("dashboard")

    try:
        assigned_field = mod.model._meta.get_field("assigned_to")
    except Exception:
        messages.error(request, f"Bulk assignment is not supported for {mod.label}.")
        return redirect("list", module=module)

    if not (assigned_field.is_relation and (assigned_field.many_to_one or assigned_field.many_to_many)):
        messages.error(request, f"Bulk assignment is not supported for {mod.label}.")
        return redirect("list", module=module)

    selected_ids = request.POST.getlist("selected_ids")
    assigned_to_id = request.POST.get("assigned_to", "").strip()
    if not selected_ids:
        messages.error(request, "Please select at least one record.")
        return redirect("list", module=module)
    if not assigned_to_id:
        messages.error(request, "Please select an employee.")
        return redirect("list", module=module)

    employee = User.objects.filter(pk=assigned_to_id, is_active=True).first()
    if employee is None:
        messages.error(request, "Selected employee is invalid or inactive.")
        return redirect("list", module=module)

    objects, error = _bulk_selected_objects(request, mod, selected_ids)
    if error:
        messages.error(request, error)
        return redirect("list", module=module)

    updated = 0
    try:
        for obj in objects:
            if assigned_field.many_to_many:
                getattr(obj, "assigned_to").set([employee])
            else:
                setattr(obj, "assigned_to", employee)
                obj.save(update_fields=["assigned_to"])
            updated += 1
    except Exception:
        logger.exception("Bulk assignment failed actor_id=%s module=%s", request.user.pk, module)
        messages.error(request, "Bulk assignment could not be completed. Please check the records and try again.")
        return redirect("list", module=module)

    if updated:
        try:
            send_push_notification(
                user=employee,
                title=f"New {mod.plural} Assigned",
                body=f"You have been assigned {updated} {mod.plural.lower()} record(s).",
                data={"url": f"/{module}/"},
            )
        except Exception:
            # Assignment should remain successful even if push delivery fails.
            logger.exception("Assignment notification failed employee_id=%s module=%s", employee.pk, module)

    logger.info(
        "Bulk assignment actor_id=%s module=%s count=%s employee_id=%s",
        request.user.pk, module, updated, employee.pk,
    )
    messages.success(
        request,
        f"{updated} {mod.label.lower()} record(s) assigned to "
        f"{employee.get_full_name() or employee.username}.",
    )
    return redirect("list", module=module)


@login_required
@require_POST
def bulk_modify(request, module):
    """Display and apply validated changes to selected records in a module."""
    if role_of(request.user) not in ("admin", "manager"):
        raise PermissionDenied("You don't have permission to bulk modify records.")

    mod = MODULES.get(module)
    if not mod:
        raise Http404("Module not found")

    selected_ids = request.POST.getlist("selected_ids")
    objects, error = _bulk_selected_objects(request, mod, selected_ids)    
    if error:
        messages.error(request, error)
        return redirect("list", module=module)

    apply_changes = request.POST.get("apply_changes") == "1"
    if not apply_changes:
        BulkForm, available_fields = _bulk_modify_form_class(mod)
        if not available_fields:
            messages.error(request, f"No editable fields are configured for bulk modification in {mod.label}.")
            return redirect("list", module=module)
        form = BulkForm()
        return render(request, "crm/bulk_modify.html", {
            "module": mod,
            "form": form,
            "selected_ids": [str(obj.pk) for obj in objects],
            "selected_count": len(objects),
            "available_fields": list(available_fields),
        })

    selected_fields = request.POST.getlist("apply_fields")
    if not selected_fields:
        messages.error(request, "Select at least one field to update.")
        return redirect("list", module=module)

    BulkForm, available_fields = _bulk_modify_form_class(mod, selected_fields)
    invalid_fields = set(selected_fields) - available_fields
    if invalid_fields or not BulkForm.base_fields:
        messages.error(request, "One or more selected fields are not allowed for bulk modification.")
        return redirect("list", module=module)

    form = BulkForm(request.POST)
    if not form.is_valid():
        return render(request, "crm/bulk_modify.html", {
            "module": mod,
            "form": form,
            "selected_ids": [str(obj.pk) for obj in objects],
            "selected_count": len(objects),
            "available_fields": list(available_fields),
            "selected_fields": selected_fields,
            "apply_changes": True,
        })

    # Re-check permissions immediately before writing, because permissions or
    # ownership may have changed since the selection screen was displayed.
    objects, error = _bulk_selected_objects(request, mod, selected_ids)
    if error:
        messages.error(request, error)
        return redirect("list", module=module)

    updated = 0
    try:
        for obj in objects:
            many_to_many_updates = []
            for name, value in form.cleaned_data.items():
                model_field = mod.model._meta.get_field(name)
                if model_field.many_to_many:
                    many_to_many_updates.append((model_field, value))
                else:
                    setattr(obj, name, value)

            obj.save()
            for model_field, value in many_to_many_updates:
                model_field.save_form_data(obj, value)
            updated += 1
    except Exception:
        logger.exception("Bulk modification failed actor_id=%s module=%s", request.user.pk, module)
        messages.error(request, "Bulk modification could not be completed. Please review the selected values and try again.")
        return redirect("list", module=module)

    logger.info(
        "Bulk modification actor_id=%s module=%s count=%s fields=%s",
        request.user.pk, module, updated, ",".join(selected_fields),
    )
    messages.success(request, f"Successfully updated {updated} {mod.label.lower()} record(s).")
    return redirect("list", module=module)



@login_required
@require_POST
def register_notification_device(request):
    try:
        data = json.loads(request.body)

        token = data.get("token")
        device_name = data.get("device_name", "Browser")
        is_active = data.get("is_active", True)

        if not token:
            return JsonResponse(
                {
                    "success": False,
                    "error": "FCM token is required"
                },
                status=400
            )

        if not isinstance(is_active, bool):
            return JsonResponse(
                {
                    "success": False,
                    "error": "Invalid notification status"
                },
                status=400
            )

        if not is_active:
            updated = NotificationDevice.objects.filter(
                token=token,
                user=request.user
            ).update(is_active=False)

            return JsonResponse({
                "success": True,
                "message": "Notifications disabled",
                "updated": updated
            })

        device, created = NotificationDevice.objects.update_or_create(
            token=token,
            defaults={
                "user": request.user,
                "device_name": device_name,
                "is_active": True,
            }
        )

        return JsonResponse({
            "success": True,
            "message": "Device registered successfully",
            "created": created,
        })

    except (json.JSONDecodeError, TypeError):
        return JsonResponse(
            {
                "success": False,
                "error": "Invalid request data"
            },
            status=400
        )

def firebase_messaging_sw(request):
    javascript = render_to_string(
        "crm/firebase-messaging-sw.js"
    )

    response = HttpResponse(
        javascript,
        content_type="application/javascript"
    )

    response["Service-Worker-Allowed"] = "/"
    response["Cache-Control"] = "no-cache"

    return response
