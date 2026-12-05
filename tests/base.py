import io

from django.core.management import call_command
from django.test import TestCase

from apps.catalog.models import ResearchAsset
from apps.identity.models import UserAccount

PASSWORD = "demo12345"


class DemoDataTestCase(TestCase):
    """Setiap kelas uji memakai data demo yang sama dengan aplikasi (seed_demo)."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=io.StringIO())

    def user(self, username):
        return UserAccount.objects.get(username=username)

    def login(self, username):
        self.client.logout()
        ok = self.client.login(username=username, password=PASSWORD)
        assert ok, f"login gagal: {username}"
        return self.user(username)

    def asset(self, kode):
        return ResearchAsset.objects.get(kode_aset=kode)
