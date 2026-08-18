"""Dashboard KPI wiring test."""
from django.contrib.auth import get_user_model
from django.test import Client, TestCase

from apps.core.permissions import assign_role, seed_default_groups
from apps.justins.models import Justin, STATUS_ON_AIR
from apps.tickers.models import Ticker


class DashboardTest(TestCase):
    def test_kpis_reflect_live_counts(self):
        seed_default_groups()
        admin = get_user_model().objects.create_superuser("admin", "a@b.c", "pw")
        assign_role(admin, "admin")
        Ticker.objects.create(text="x", status="approved", created_by=admin, updated_by=admin)
        Justin.objects.create(headline="y", status=STATUS_ON_AIR, created_by=admin, updated_by=admin)

        client = Client()
        client.force_login(admin)
        resp = client.get("/")
        self.assertEqual(resp.status_code, 200)
        labels = {k["label"]: k["value"] for k in resp.context["kpis"]}
        self.assertEqual(labels["Live Tickers"], 1)
        self.assertEqual(labels["On-Air Justins"], 1)
