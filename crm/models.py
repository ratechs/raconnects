"""Data model. Field names and dropdown values follow Suite DJso exports map cleanly."""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Max
import uuid
User = settings.AUTH_USER_MODEL


def C(*values):
    """Build a choices list where stored value == label (like Suite DJdropdowns)."""
    return [(v, v) for v in values]


LEAD_SOURCES = C("Cold Call", "Existing Customer", "Self Generated", "Employee", "Partner", "Public Relations",
                 "Direct Mail", "Conference", "Trade Show", "Web Site", "Word of mouth", "Email", "Campaign", "Other")
INDUSTRIES = C("Apparel", "Banking", "Biotechnology", "Chemicals", "Communications", "Construction", "Consulting",
               "Education", "Electronics", "Energy", "Engineering", "Entertainment", "Environmental", "Finance",
               "Government", "Healthcare", "Hospitality", "Insurance", "Machinery", "Manufacturing", "Media",
               "Not For Profit", "Recreation", "Retail", "Shipping", "Technology", "Telecommunications",
               "Transportation", "Utilities", "Other")
ACCOUNT_TYPES = C("Customer", "Prospect", "Partner", "Reseller", "Investor", "Competitor", "Other")
SALUTATIONS = C("Mr.", "Ms.", "Mrs.", "Miss", "Dr.", "Prof.")
LEAD_STATUSES = C("New", "Assigned", "In Process", "Converted", "Recycled", "Dead")
OPP_STAGES = C("Prospecting", "Qualification", "Needs Analysis", "Value Proposition", "Id. Decision Makers",
               "Perception Analysis", "Proposal/Price Quote", "Negotiation/Review", "Closed Won", "Closed Lost")
OPP_TYPES = C("Existing Business", "New Business")
STAGE_PROBABILITY = {
    "Prospecting": 10, "Qualification": 20, "Needs Analysis": 25, "Value Proposition": 30,
    "Id. Decision Makers": 40, "Perception Analysis": 50, "Proposal/Price Quote": 65,
    "Negotiation/Review": 80, "Closed Won": 100, "Closed Lost": 0,
}
CASE_STATUSES = C("New", "Assigned", "Pending Input", "Closed", "Rejected", "Duplicate")
CASE_PRIORITIES = C("P1", "P2", "P3")
CASE_TYPES = C("Administration", "Product", "User")
TASK_STATUSES = C("Not Started", "In Progress", "Completed", "Pending Input", "Deferred")
TASK_PRIORITIES = C("High", "Medium", "Low")
CALL_STATUSES = C("Planned", "Held", "Not Held")
CALL_DIRECTIONS = C("Outbound", "Inbound")
MEETING_STATUSES = C("Planned", "Held", "Not Held")
CAMPAIGN_STATUSES = C("Planning", "Active", "Inactive", "Complete")
CAMPAIGN_TYPES = C("Email", "Telesales", "Mail", "Print", "Web", "Radio", "Television", "Newsletter")
DOC_STATUSES = C("Active", "Draft", "Expired")
QUOTE_STAGES = C("Draft", "Negotiation", "Delivered", "On Hold", "Confirmed", "Closed Accepted",
                 "Closed Lost", "Closed Dead")
ROLES = [("admin", "Administrator"), ("manager", "Manager"), ("user", "Sales user"), ("readonly", "Read-only")]


def generate_lead_code():
    return f"RAC{uuid.uuid4().hex[:10].upper()}"

class Record(models.Model):
    """Fields every CRM record carries (SuiteCRM's SugarBean basics)."""
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+", editable=False)
    assigned_to = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="+", verbose_name="assigned to", default="Unassigned")
    description = models.TextField(blank=True)

    class Meta:
        abstract = True


class Numbered(models.Model):
    """Auto-incrementing human-friendly number (case #, quote #)."""
    number = models.PositiveIntegerField(default=0, editable=False, db_index=True)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.number:
            top = type(self).objects.aggregate(top=Max("number"))["top"] or 0
            self.number = top + 1
        super().save(*args, **kwargs)


class Account(Record):
    name = models.CharField(max_length=150, db_index=True)
    account_type = models.CharField("type", max_length=30, choices=ACCOUNT_TYPES, blank=True)
    industry = models.CharField(max_length=40, choices=INDUSTRIES, blank=True)
    website = models.URLField(blank=True)
    phone = models.CharField("office phone", max_length=40, blank=True)
    email = models.EmailField(blank=True)
    employees = models.PositiveIntegerField(null=True, blank=True)
    annual_revenue = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    billing_street = models.CharField("billing street", max_length=200, blank=True)
    billing_city = models.CharField("billing city", max_length=80, blank=True)
    billing_state = models.CharField("billing state", max_length=80, blank=True)
    billing_postal = models.CharField("billing postal code", max_length=20, blank=True)
    billing_country = models.CharField("billing country", max_length=80, blank=True)

    def __str__(self):
        return self.name


class Person(Record):
    salutation = models.CharField(max_length=10, choices=SALUTATIONS, blank=True)
    first_name = models.CharField(max_length=60, blank=True)
    last_name = models.CharField(max_length=80, db_index=True, blank=True)
    title = models.CharField(max_length=100, blank=True)
    department = models.CharField(max_length=100, blank=True)
    email = models.EmailField(blank=True)
    phone_work = models.CharField("office phone", max_length=40, blank=True)
    phone_mobile = models.CharField("mobile", max_length=40, blank=True)
    lead_source = models.CharField(max_length=40, choices=LEAD_SOURCES, blank=True)

    class Meta:
        abstract = True

    @property
    def full_name(self):
        return " ".join(p for p in (self.first_name, self.last_name) if p).strip()

    def __str__(self):
        return self.full_name or "(unnamed)"


class Contact(Person):
    account = models.ForeignKey(Account, null=True, blank=True, on_delete=models.SET_NULL, related_name="contacts")
    mailing_city = models.CharField("city", max_length=80, blank=True)
    mailing_country = models.CharField("country", max_length=80, blank=True)


class Campaign(Record):
    name = models.CharField(max_length=150, db_index=True)
    status = models.CharField(max_length=20, choices=CAMPAIGN_STATUSES, default="Planning", db_index=True)
    campaign_type = models.CharField("type", max_length=20, choices=CAMPAIGN_TYPES, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    budget = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    actual_cost = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    expected_revenue = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    impressions = models.PositiveIntegerField(null=True, blank=True)

    def __str__(self):
        return self.name


class Lead(Person):
    lead_code = models.CharField( "Lead Code", max_length=20, unique=True,default=generate_lead_code,editable=False )
    company = models.CharField("account name", max_length=150, blank=True)
    website = models.URLField(blank=True)
    status = models.CharField(max_length=20, choices=LEAD_STATUSES, default="New", db_index=True)
    campaign = models.ForeignKey(Campaign, null=True, blank=True, on_delete=models.SET_NULL, related_name="leads")
    city = models.CharField(max_length=80, blank=True)
    country = models.CharField(max_length=80, blank=True)
    converted = models.BooleanField(default=False, editable=False)
    converted_contact = models.ForeignKey(Contact, null=True, blank=True, on_delete=models.SET_NULL,
                                          related_name="+", editable=False)
    converted_account = models.ForeignKey(Account, null=True, blank=True, on_delete=models.SET_NULL,
                                          related_name="+", editable=False)


class Opportunity(Record):
    name = models.CharField(max_length=150, db_index=True)
    account = models.ForeignKey(Account, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="opportunities")
    contact = models.ForeignKey(Contact, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="opportunities")
    stage = models.CharField("sales stage", max_length=30, choices=OPP_STAGES, default="Prospecting", db_index=True)
    amount = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal("0"))
    probability = models.PositiveSmallIntegerField(default=10)
    expected_close = models.DateField("expected close date", null=True, blank=True)
    lead_source = models.CharField(max_length=40, choices=LEAD_SOURCES, blank=True)
    opp_type = models.CharField("type", max_length=30, choices=OPP_TYPES, blank=True)
    next_step = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return self.name

    @property
    def weighted_amount(self):
        return (self.amount or Decimal("0")) * self.probability / 100


class Case(Numbered, Record):
    name = models.CharField("subject", max_length=200)
    account = models.ForeignKey(Account, null=True, blank=True, on_delete=models.SET_NULL, related_name="cases")
    contact = models.ForeignKey(Contact, null=True, blank=True, on_delete=models.SET_NULL, related_name="cases")
    status = models.CharField(max_length=20, choices=CASE_STATUSES, default="New", db_index=True)
    priority = models.CharField(max_length=5, choices=CASE_PRIORITIES, default="P2")
    case_type = models.CharField("type", max_length=20, choices=CASE_TYPES, blank=True)
    resolution = models.TextField(blank=True)

    def __str__(self):
        return f"#{self.number} {self.name}"


class Activity(Record):
    """Base for tasks / calls / meetings / notes, linked to any record by (module key, id)."""
    name = models.CharField("subject", max_length=200)
    parent_module = models.CharField(max_length=30, blank=True, editable=True)
    parent_id = models.CharField(max_length=40, blank=True, db_index=True)

    class Meta:
        abstract = True

    def __str__(self):
        return self.name

    @property
    def parent(self):
        if not (self.parent_module and self.parent_id):
            return None
        from .registry import MODULES
        mod = MODULES.get(self.parent_module)
        if mod is None:
            return None
        try:
            return mod.model.objects.get(pk=self.parent_id)
        except Exception:  # missing/deleted parent or malformed id: show nothing rather than fail
            return None


class Task(Activity):
    status = models.CharField(max_length=20, choices=TASK_STATUSES, default="Not Started", db_index=True)
    priority = models.CharField(max_length=10, choices=TASK_PRIORITIES, default="Medium")
    start_date = models.DateTimeField(null=True, blank=True)
    due_date = models.DateTimeField(null=True, blank=True)


class Call(Activity):
    status = models.CharField(max_length=20, choices=CALL_STATUSES, default="Planned")
    direction = models.CharField(max_length=10, choices=CALL_DIRECTIONS, default="Outbound")
    start = models.DateTimeField("start date", null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(default=15)


class Meeting(Activity):
    status = models.CharField(max_length=20, choices=MEETING_STATUSES, default="Planned")
    location = models.CharField(max_length=200, blank=True)
    start = models.DateTimeField("start date", null=True, blank=True)
    end = models.DateTimeField("end date", null=True, blank=True)


class Note(Activity):
    """The note body lives in `description`."""


class Document(Record):
    name = models.CharField("document name", max_length=200)
    file = models.FileField(upload_to="documents/%Y/%m/")
    category = models.CharField(max_length=60, blank=True)
    doc_status = models.CharField("status", max_length=20, choices=DOC_STATUSES, default="Active")
    publish_date = models.DateField(null=True, blank=True)
    expiration_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return self.name


class Product(Record):
    name = models.CharField(max_length=150)
    sku = models.CharField("part number", max_length=60, blank=True)
    category = models.CharField(max_length=80, blank=True)
    price = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))
    cost = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    active = models.BooleanField(default=True)
    url = models.URLField(blank=True)

    def __str__(self):
        return self.name


class Quote(Numbered, Record):
    name = models.CharField("title", max_length=200)
    account = models.ForeignKey(Account, null=True, blank=True, on_delete=models.SET_NULL, related_name="quotes")
    opportunity = models.ForeignKey(Opportunity, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="quotes")
    stage = models.CharField(max_length=20, choices=QUOTE_STAGES, default="Draft", db_index=True)
    valid_until = models.DateField(null=True, blank=True)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0"))
    tax_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0"))
    subtotal = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal("0"), editable=False)
    total = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal("0"), editable=False)

    def __str__(self):
        return f"Q-{self.number:04d} {self.name}"

    def recalculate(self):
        subtotal = sum((line.line_total for line in self.lines.all()), Decimal("0"))
        discounted = subtotal * (Decimal("100") - self.discount_percent) / Decimal("100")
        self.subtotal = subtotal.quantize(Decimal("0.01"))
        self.total = (discounted * (Decimal("100") + self.tax_percent) / Decimal("100")).quantize(Decimal("0.01"))


class QuoteLine(models.Model):
    quote = models.ForeignKey(Quote, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(Product, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    name = models.CharField("item", max_length=200, blank=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("1"))
    unit_price = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0"))

    @property
    def line_total(self):
        return (self.quantity or Decimal("0")) * (self.unit_price or Decimal("0"))

    def __str__(self):
        return self.name


class Profile(models.Model):
    """Per-user CRM settings. Roles are a lightweight replacement for Suite DJACL roles."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=10, choices=ROLES, default="user")
    job_title = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=40, blank=True)

    def __str__(self):
        return f"{self.user} ({self.get_role_display()})"


class NotificationDevice(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="notification_devices"
    )

    token = models.TextField(unique=True)

    device_name = models.CharField(
        max_length=100,
        blank=True
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.device_name or 'Browser'}"