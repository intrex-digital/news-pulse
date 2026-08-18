"""Tests for the Ticker workflow, RBAC and audit integration."""
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from apps.audit.models import AuditLog
from apps.core.permissions import assign_role, seed_default_groups
from apps.tickers import services
from apps.tickers.models import (
    STATUS_APPROVED,
    STATUS_DRAFT,
    STATUS_ON_AIR,
    STATUS_PENDING,
    Ticker,
)


class TickerWorkflowTest(TestCase):
    def setUp(self):
        seed_default_groups()
        self.agent = get_user_model().objects.create_user("agent", "a@b.c", "pw")
        assign_role(self.agent, "ticker_agent")
        self.admin = get_user_model().objects.create_superuser("admin", "a@b.c", "pw")
        assign_role(self.admin, "admin")

    def test_full_workflow_and_live_queryset(self):
        t = services.create_ticker(user=self.agent, text="Breaking")
        self.assertEqual(t.status, STATUS_DRAFT)

        services.submit_for_approval(t, user=self.agent)
        self.assertEqual(t.status, STATUS_PENDING)

        services.approve_ticker(t, user=self.admin)
        self.assertEqual(t.status, STATUS_APPROVED)

        services.set_on_air(t, user=self.agent)
        self.assertEqual(t.status, STATUS_ON_AIR)
        self.assertTrue(Ticker.objects.live().filter(pk=t.pk).exists())

    def test_invalid_transition_rejected(self):
        t = services.create_ticker(user=self.agent, text="X")
        with self.assertRaises(ValueError):
            services.approve_ticker(t, user=self.admin)  # draft -> approved is invalid

    def test_create_is_audited(self):
        services.create_ticker(user=self.agent, text="X")
        self.assertTrue(
            AuditLog.objects.filter(action="create", entity_type="ticker").exists()
        )

    def test_agent_cannot_approve_via_view(self):
        t = services.create_ticker(user=self.agent, text="X")
        services.submit_for_approval(t, user=self.agent)
        client = Client()
        client.force_login(self.agent)
        resp = client.post(reverse("tickers:transition", args=[t.pk, "approve"]))
        self.assertEqual(resp.status_code, 403)
        t.refresh_from_db()
        self.assertEqual(t.status, STATUS_PENDING)  # unchanged


class TickerModelTest(TestCase):
    def test_soft_delete_keeps_row(self):
        seed_default_groups()
        agent = get_user_model().objects.create_user("agent", "a@b.c", "pw")
        assign_role(agent, "ticker_agent")
        t = services.create_ticker(user=agent, text="X")
        services.delete_ticker(t, user=agent)
        self.assertTrue(Ticker.objects.filter(pk=t.pk).exists())
        self.assertTrue(Ticker.objects.active().filter(pk=t.pk).exists() is False)
