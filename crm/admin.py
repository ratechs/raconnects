from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from . import models as m

User = get_user_model()


class ProfileInline(admin.StackedInline):
    model = m.Profile
    can_delete = False
    extra = 0


class UserAdmin(BaseUserAdmin):
    inlines = [ProfileInline]


try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass
admin.site.register(User, UserAdmin)

for model in (m.Account, m.Contact, m.Lead, m.Opportunity, m.Case, m.Task, m.Call, m.Meeting, m.Note,
              m.Document, m.Campaign, m.Product, m.Quote, m.QuoteLine):
    admin.site.register(model)
