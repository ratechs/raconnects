"""Module registry: one declarative entry per CRM module drives lists, forms, detail pages,
kanban boards, CSV import/export, search and URLs (the Django take on SuiteCRM's metadata defs)."""
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Optional

from . import models as m


@dataclass
class Module:
    key: str
    model: type
    label: str
    plural: str
    icon: str
    group: str
    columns: list                       # extra list columns after the name column
    form: list                          # editable fields, in order
    groups: list                        # detail-page sections: [(title, [field, ...])]
    name_field: str = "name"            # field the first column sorts by
    search: list = field(default_factory=list)
    filters: list = field(default_factory=list)    # choice fields offered as list filters
    card: list = field(default_factory=list)       # fields shown on kanban cards
    kanban: Optional[str] = None
    kanban_exclude: list = field(default_factory=list)
    related: list = field(default_factory=list)    # [(title, module_key, fk_field)]
    activities: bool = False
    inline: bool = False
    has_file: bool = False
    order: str = "-created_at"

    @property
    def importable(self):
        return not (self.inline or self.has_file)


PARENT = ["parent_module", "parent_id"]

_MODULES = [
    Module(
        key="accounts", model=m.Account, label="Account", plural="Accounts", icon="accounts", group="Sales",
        columns=["industry", "account_type", "phone", "billing_city", "assigned_to"],
        form=["name", "account_type", "industry", "website", "phone", "email", "employees", "annual_revenue",
              "billing_street", "billing_city", "billing_state", "billing_postal", "billing_country",
              "assigned_to", "description"],
        groups=[("Overview", ["account_type", "industry", "website", "phone", "email", "employees", "annual_revenue"]),
                ("Address", ["billing_street", "billing_city", "billing_state", "billing_postal", "billing_country"])],
        search=["name", "website", "billing_city", "email"], filters=["account_type", "industry"],
        related=[("Contacts", "contacts", "account"), ("Opportunities", "opportunities", "account"),
                 ("Cases", "cases", "account"), ("Quotes", "quotes", "account")],
        activities=True,
    ),
    Module(
        key="contacts", model=m.Contact, label="Contact", plural="Contacts", icon="contacts", group="Sales",
        name_field="last_name",
        columns=["account", "title", "email", "phone_work", "assigned_to"],
        form=["salutation", "first_name", "last_name", "account", "title", "department", "email", "phone_work",
              "phone_mobile", "lead_source", "mailing_city", "mailing_country", "assigned_to", "description"],
        groups=[("Overview", ["account", "title", "department", "lead_source"]),
                ("Contact details", ["email", "phone_work", "phone_mobile", "mailing_city", "mailing_country"])],
        search=["first_name", "last_name", "email", "phone_work", "title"], filters=["lead_source"],
        related=[("Opportunities", "opportunities", "contact"), ("Cases", "cases", "contact")],
        activities=True,
    ),
    Module(
        key="leads", model=m.Lead, label="Lead", plural="Leads", icon="leads", group="Sales",
        name_field="last_name",
        columns=["lead_code","title","description","status", "lead_source", "email", "phone_mobile","assigned_to"],
        form=["salutation", "first_name", "last_name", "company", "title", "email", "phone_work", "phone_mobile",
              "website", "status", "lead_source", "campaign", "city", "country", "assigned_to", "description"],
        groups=[("Overview", ["company", "status", "lead_source", "campaign", "title", "website"]),
                ("Contact details", ["email", "phone_work", "phone_mobile", "city", "country"])],
        search=["first_name", "last_name", "company", "email", "title", "lead_code"], filters=["status", "lead_source"],
        kanban="status", kanban_exclude=["Converted"], card=["company", "lead_source"], activities=True,
    ),
    Module(
        key="opportunities", model=m.Opportunity, label="Opportunity", plural="Opportunities",
        icon="opportunities", group="Sales",
        columns=["account", "stage", "amount", "expected_close", "assigned_to"],
        form=["name", "account", "contact", "stage", "amount", "probability", "expected_close", "lead_source",
              "opp_type", "next_step", "assigned_to", "description"],
        groups=[("Deal", ["account", "contact", "stage", "amount", "probability", "expected_close"]),
                ("More", ["lead_source", "opp_type", "next_step"])],
        search=["name", "next_step"], filters=["stage", "lead_source"],
        kanban="stage", card=["account", "amount"], related=[("Quotes", "quotes", "opportunity")],
        activities=True,
    ),
    Module(
        key="cases", model=m.Case, label="Case", plural="Cases", icon="cases", group="Support",
        name_field="number",
        columns=["account", "status", "priority", "case_type", "assigned_to"],
        form=["name", "account", "contact", "status", "priority", "case_type", "resolution", "assigned_to",
              "description"],
        groups=[("Case", ["account", "contact", "status", "priority", "case_type"]),
                ("Resolution", ["resolution"])],
        search=["name", "resolution"], filters=["status", "priority"],
        kanban="status", card=["account", "priority"], activities=True,
    ),
    Module(
        key="tasks", model=m.Task, label="Task", plural="Tasks", icon="tasks", group="Activities",
        columns=["status", "priority", "due_date", "assigned_to"],
        form=["name", "status", "priority", "start_date", "due_date"] + PARENT + ["assigned_to", "description"],
        groups=[("Task", ["status", "priority", "start_date", "due_date"])],
        search=["name", "description"], filters=["status", "priority"],
        kanban="status", card=["priority", "due_date"], order="-created_at",
    ),
    Module(
        key="calls", model=m.Call, label="Call", plural="Calls", icon="calls", group="Activities",
        columns=["status", "direction", "start", "duration_minutes", "assigned_to"],
        form=["name", "status", "direction", "start", "duration_minutes"] + PARENT + ["assigned_to", "description"],
        groups=[("Call", ["status", "direction", "start", "duration_minutes"])],
        search=["name", "description"], filters=["status", "direction"], order="-start",
    ),
    Module(
        key="meetings", model=m.Meeting, label="Meeting", plural="Meetings", icon="meetings", group="Activities",
        columns=["status", "location", "start", "end", "assigned_to"],
        form=["name", "status", "location", "start", "end"] + PARENT + ["assigned_to", "description"],
        groups=[("Meeting", ["status", "location", "start", "end"])],
        search=["name", "location", "description"], filters=["status"], order="-start",
    ),
    Module(
        key="notes", model=m.Note, label="Note", plural="Notes", icon="notes", group="Activities",
        columns=["created_by", "updated_at"],
        form=["name", "description"] + PARENT,
        groups=[],
        search=["name", "description"],
    ),
    Module(
        key="campaigns", model=m.Campaign, label="Campaign", plural="Campaigns", icon="campaigns",
        group="Marketing",
        columns=["status", "campaign_type", "start_date", "end_date", "budget", "assigned_to"],
        form=["name", "status", "campaign_type", "start_date", "end_date", "budget", "actual_cost",
              "expected_revenue", "impressions", "assigned_to", "description"],
        groups=[("Campaign", ["status", "campaign_type", "start_date", "end_date"]),
                ("Budget", ["budget", "actual_cost", "expected_revenue", "impressions"])],
        search=["name", "description"], filters=["status", "campaign_type"],
        related=[("Leads", "leads", "campaign")], activities=True,
    ),
    Module(
        key="products", model=m.Product, label="Product", plural="Products", icon="products", group="Catalog",
        columns=["sku", "category", "price", "cost", "active"],
        form=["name", "sku", "category", "price", "cost", "active", "url", "assigned_to", "description"],
        groups=[("Product", ["sku", "category", "price", "cost", "active", "url"])],
        search=["name", "sku", "category"],
    ),
    Module(
        key="quotes", model=m.Quote, label="Quote", plural="Quotes", icon="quotes", group="Catalog",
        columns=["account", "stage", "valid_until", "total", "assigned_to"],
        form=["name", "account", "opportunity", "stage", "valid_until", "discount_percent", "tax_percent",
              "assigned_to", "description"],
        groups=[("Quote", ["account", "opportunity", "stage", "valid_until", "discount_percent", "tax_percent",
                           "subtotal", "total"])],
        search=["name"], filters=["stage"], inline=True,
    ),
    Module(
        key="documents", model=m.Document, label="Document", plural="Documents", icon="documents",
        group="Content",
        columns=["category", "doc_status", "publish_date", "assigned_to"],
        form=["name", "file", "category", "doc_status", "publish_date", "expiration_date", "assigned_to",
              "description"],
        groups=[("Document", ["category", "doc_status", "publish_date", "expiration_date"])],
        search=["name", "category"], filters=["doc_status"], has_file=True,
    ),
]

MODULES = OrderedDict((mod.key, mod) for mod in _MODULES)
_BY_MODEL = {mod.model: mod for mod in _MODULES}


def by_model(model):
    return _BY_MODEL.get(model)


def _nav():
    groups = OrderedDict()
    for mod in _MODULES:
        groups.setdefault(mod.group, []).append(mod)
    return list(groups.items())


NAV = _nav()
ACTIVITY_MODULES = [MODULES[k] for k in ("tasks", "calls", "meetings", "notes")]
