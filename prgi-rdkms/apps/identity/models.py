"""C1 Identitas & Hak Akses: USER_ACCOUNT, ROLE, USER_ROLE (Tugas 4)."""
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class Role(models.Model):
    PENELITI = "Peneliti"
    DATA_STEWARD = "Data Steward"
    KOORDINATOR = "Koordinator"
    ADMINISTRATOR = "Administrator"
    PIMPINAN = "Pimpinan"
    CHOICES = [(r, r) for r in (PENELITI, DATA_STEWARD, KOORDINATOR, ADMINISTRATOR, PIMPINAN)]

    nama_peran = models.CharField(max_length=30, unique=True, choices=CHOICES)
    cakupan = models.CharField(max_length=120, blank=True)

    class Meta:
        db_table = "role"
        verbose_name = "peran"
        verbose_name_plural = "peran"

    def __str__(self):
        return self.nama_peran


class UserAccount(AbstractUser):
    """Akun login. Bisa milik peneliti atau staf non-peneliti (mis. administrator)."""

    STATUS_CHOICES = [("Aktif", "Aktif"), ("Nonaktif", "Nonaktif")]

    researcher = models.OneToOneField(
        "registry.Researcher",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="user_account",
    )
    status_akun = models.CharField(max_length=10, choices=STATUS_CHOICES, default="Aktif")
    roles = models.ManyToManyField(Role, through="UserRole", related_name="users")

    class Meta:
        db_table = "user_account"
        verbose_name = "akun pengguna"
        verbose_name_plural = "akun pengguna"

    def __str__(self):
        return self.display_name

    @property
    def display_name(self):
        if self.researcher_id:
            return self.researcher.nama_lengkap
        return self.get_full_name() or self.username

    def role_names(self):
        if not hasattr(self, "_role_cache"):
            self._role_cache = set(self.roles.values_list("nama_peran", flat=True))
        return self._role_cache

    def has_role(self, *names):
        return bool(self.role_names() & set(names))

    @property
    def is_steward(self):
        return self.has_role(Role.DATA_STEWARD)


class UserRole(models.Model):
    user = models.ForeignKey(UserAccount, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.PROTECT)
    tgl_berlaku = models.DateField(default=timezone.localdate)

    class Meta:
        db_table = "user_role"
        constraints = [
            models.UniqueConstraint(fields=["user", "role"], name="uniq_user_role"),
        ]
