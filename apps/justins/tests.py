"""Tests for the Justin (lower-third) workflow and live queryset."""
from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.core.permissions import assign_role, seed_default_groups
from apps.justins import services
from apps.justins.models import STATUS_APPROVED, STATUS_DRAFT, STATUS_ON_AIR, Justin


class JustinWorkflowTest(TestCase):
    def setUp(self):
        seed_default_groups()
        self.agent = get_user_model().objects.create_user("agent", "a@b.c", "pw")
        assign_role(self.agent, "justin_agent")
        self.admin = get_user_model().objects.create_superuser("admin", "a@b.c", "pw")
        assign_role(self.admin, "admin")

    def test_full_workflow(self):
        j = services.create_justin(user=self.agent, headline="Breaking")
        self.assertEqual(j.status, STATUS_DRAFT)
        services.submit_for_approval(j, user=self.agent)
        services.approve_justin(j, user=self.admin)
        services.set_on_air(j, user=self.agent)
        self.assertEqual(j.status, STATUS_ON_AIR)
        self.assertTrue(Justin.objects.live().filter(pk=j.pk).exists())

    def test_invalid_transition_rejected(self):
        j = services.create_justin(user=self.agent, headline="X")
        with self.assertRaises(ValueError):
            services.approve_justin(j, user=self.admin)
