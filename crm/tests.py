"""Smoke tests. They need a reachable MongoDB (see README); run: python manage.py test"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Account, Profile, Quote, QuoteLine

User = get_user_model()


class SmokeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("tester", password="pw-123456")
        self.client.login(username="tester", password="pw-123456")

    def test_login_required(self):
        self.client.logout()
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])

    def test_dashboard_and_lists_render(self):
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
        for key in ("accounts", "contacts", "leads", "opportunities", "cases", "tasks", "quotes"):
            self.assertEqual(self.client.get(reverse("list", kwargs={"module": key})).status_code, 200, key)

    def test_create_account(self):
        response = self.client.post(reverse("create", kwargs={"module": "accounts"}), {"name": "ACME"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Account.objects.filter(name="ACME").count(), 1)

    def test_readonly_cannot_create(self):
        Profile.objects.filter(user=self.user).update(role="readonly")
        response = self.client.post(reverse("create", kwargs={"module": "accounts"}), {"name": "Nope"})
        self.assertEqual(response.status_code, 403)

    def test_quote_totals(self):
        quote = Quote.objects.create(name="Q", tax_percent=10)
        QuoteLine.objects.create(quote=quote, name="Item", quantity=2, unit_price=50)
        quote.recalculate()
        self.assertEqual(str(quote.total), "110.00")
