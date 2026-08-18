"""RBAC tests for user management access control."""
from django.contrib.auth import get_user_model
from django.test import Client, TestCase

from apps.core.permissions import assign_role, seed_default_groups


class RbacTest(TestCase):
    def test_agent_cannot_view_users(self):
        seed_default_groups()
        agent = get_user_model().objects.create_user("agent", "a@b.c", "pw")
        assign_role(agent, "ticker_agent")
        client = Client()
        client.force_login(agent)
        self.assertEqual(client.get("/accounts/users/").status_code, 403)

    def test_admin_can_view_users(self):
        seed_default_groups()
        admin = get_user_model().objects.create_superuser("admin", "a@b.c", "pw")
        assign_role(admin, "admin")
        client = Client()
        client.force_login(admin)
        self.assertEqual(client.get("/accounts/users/").status_code, 200)
