"""Tests for DataLink credential encryption at rest."""
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from cryptography.fernet import Fernet

from apps.core.permissions import assign_role, seed_default_groups
from apps.datalink import services
from apps.datalink.models import DataLinkConnection

KEY = Fernet.generate_key().decode()


@override_settings(DATALINK_FERNET_KEY=KEY)
class DataLinkCryptoTest(TestCase):
    def setUp(self):
        seed_default_groups()
        self.admin = get_user_model().objects.create_superuser("admin", "a@b.c", "pw")
        assign_role(self.admin, "admin")

    def test_password_encrypted_at_rest(self):
        conn = services.create_connection(
            user=self.admin, name="CG", host="db.tv", port=5432,
            db_name="news_pulse", db_user="datalink_ro", password="Sup3rSecret!",
        )
        self.assertNotEqual(conn.password_enc, "Sup3rSecret!")
        self.assertEqual(conn.password, "Sup3rSecret!")

    def test_edit_keeps_password_when_blank(self):
        conn = services.create_connection(
            user=self.admin, name="CG", host="db.tv", port=5432,
            db_name="news_pulse", db_user="datalink_ro", password="Sup3rSecret!",
        )
        services.update_connection(conn, user=self.admin, password=None, description="edited")
        conn.refresh_from_db()
        self.assertEqual(conn.password, "Sup3rSecret!")
        self.assertEqual(conn.description, "edited")

    def test_rbac_admin_only(self):
        from django.test import Client
        from django.core.exceptions import PermissionDenied

        client = Client()
        client.force_login(self.admin)
        self.assertEqual(client.get("/datalink/").status_code, 200)
