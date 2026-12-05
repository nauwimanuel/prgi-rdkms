"""
Konfigurasi Django untuk prototipe PRGI-RDKMS.

Prototipe ini memakai SQLite secara bawaan supaya bisa dijalankan tanpa
memasang server basis data. Jika variabel lingkungan POSTGRES_DB diisi,
aplikasi otomatis memakai PostgreSQL (sesuai rancangan Praktikum 12).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "hanya-untuk-pengembangan-ganti-di-produksi"
)
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = ["*"]
CSRF_TRUSTED_ORIGINS = [
    "https://*.app.github.dev",  # GitHub Codespaces
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    "rest_framework",
    # Modul domain (nomor komponen mengikuti Praktikum 12)
    "apps.identity",       # C1 Identitas & Hak Akses
    "apps.registry",       # C2 Registri Peneliti & Unit + C3 Proyek, Penelitian & Pendanaan
    "apps.catalog",        # C4 Katalog Aset Riset
    "apps.curation",       # C5 Metadata & Kurasi
    "apps.provenance",     # C6 Provenans
    "apps.access",         # C7 Tata Kelola Akses
    "apps.discovery",      # C8 Pencarian & Penelusuran + C9 Rekomendasi
    "apps.reports",        # C10 Ringkasan & Laporan
    "apps.audit",          # C11 Jejak Audit + outbox peristiwa
    "apps.integrations",   # C12 Integrasi Eksternal (adaptor tiruan)
    "apps.notifications",  # C13 Notifikasi
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.identity.context_processors.navigation",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

if os.environ.get("POSTGRES_DB"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ["POSTGRES_DB"],
            "USER": os.environ.get("POSTGRES_USER", "postgres"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
            "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_USER_MODEL = "identity.UserAccount"
AUTH_PASSWORD_VALIDATORS = []  # prototipe: akun demo memakai kata sandi sederhana

LOGIN_URL = "identity:login"
LOGIN_REDIRECT_URL = "reports:beranda"
LOGOUT_REDIRECT_URL = "identity:login"

LANGUAGE_CODE = "id"
TIME_ZONE = "Asia/Jakarta"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# Lokasi berkas dataset (pengganti penyimpanan berkas PRGI pada rancangan)
DATASET_STORAGE = BASE_DIR / "storage" / "datasets"

# Masa berlaku tautan unduhan sementara (detik); rancangan P12: 15 menit
DOWNLOAD_LINK_MAX_AGE = 15 * 60

# Outbox diproses langsung setelah transaksi berhasil (pengganti worker Celery
# pada prototipe). Bisa juga dijalankan manual: python manage.py process_outbox
OUTBOX_PROCESS_ON_COMMIT = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.BasicAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
}
