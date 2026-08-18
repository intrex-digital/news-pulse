"""Tests for the audit log viewer and CSV export."""
from django.contrib.auth import get_user_model
from django.test import Client, TestCase

from apps.audit.models import AuditLog
from apps.core.permissions import assign_role, seed_default_groups


class AuditExportTest(TestCase):
    def setUp(self):
        seed_default_groups()
        self.admin = get_user_model().objects.create_superuser("admin", "a@b.c", "pw")
        assign_role(self.admin, "admin")
        AuditLog.objects.create(action="login", actor_username="admin")

    def test_list_renders(self):
        client = Client()
        client.force_login(self.admin)
        self.assertEqual(client.get("/audit/").status_code, 200)

    def test_export_csv(self):
        client = Client()
        client.force_login(self.admin)
        resp = client.get("/audit/export/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "text/csv")
        self.assertIn(b"timestamp", resp.content)
        self.assertIn(b"admin", resp.content)
