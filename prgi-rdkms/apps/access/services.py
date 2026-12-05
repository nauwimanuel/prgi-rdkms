"""
Facade modul Tata Kelola Akses (C7).
Alur utama B (P12): permintaan akses -> keputusan pemilik -> pemeriksaan unduhan.
Aturan bisnis yang dijalankan: T1, T2, T3, T6, T7.
"""
from django.conf import settings
from django.core import signing
from django.db import transaction
from django.utils import timezone

from apps.audit import services as audit
from apps.catalog.models import AccessClass
from apps.identity.models import Role
from apps.shared.errors import BusinessRuleError, PermissionDenied

from .models import AccessRequest

_SIGNER_SALT = "prgi-rdkms.download"


def is_owner(user, dataset):
    return user.researcher_id is not None and dataset.asset.owner_id == user.researcher_id


def can_decide(user, request):
    """T2: keputusan hanya oleh pemilik data atau Data Steward."""
    return is_owner(user, request.dataset) or user.has_role(Role.DATA_STEWARD)


def submit_request(user, dataset, tujuan, batas_waktu_akses, jenis_akses=AccessRequest.Jenis.UNDUH):
    asset = dataset.asset
    if asset.access_class == AccessClass.TERBUKA:  # T1
        raise BusinessRuleError(
            "T1", "Dataset ini berklasifikasi Terbuka sehingga dapat diunduh langsung tanpa permintaan akses."
        )
    if is_owner(user, dataset):
        raise BusinessRuleError("AKSES", "Anda adalah pemilik dataset ini; tidak perlu mengajukan akses.")
    if not tujuan or len(tujuan.strip()) < 10:
        raise BusinessRuleError(
            "AKSES", "Jelaskan tujuan penggunaan data (minimal 10 karakter).", field="tujuan"
        )
    if batas_waktu_akses is None or batas_waktu_akses <= timezone.localdate():
        raise BusinessRuleError(
            "AKSES", "Batas waktu akses harus setelah tanggal hari ini.", field="batas_waktu_akses"
        )
    if AccessRequest.objects.filter(
        dataset=dataset, pemohon=user, status_permintaan=AccessRequest.Status.DIAJUKAN
    ).exists():
        raise BusinessRuleError("AKSES", "Anda masih memiliki permintaan yang menunggu keputusan untuk dataset ini.")
    with transaction.atomic():
        req = AccessRequest.objects.create(
            dataset=dataset,
            pemohon=user,
            tujuan=tujuan.strip(),
            jenis_akses=jenis_akses,
            batas_waktu_akses=batas_waktu_akses,
        )
        audit.record(user, "Ajukan akses", "ACCESS_REQUEST", req.pk, dataset=asset.kode_aset)
        audit.emit("AccessRequested", request_id=req.pk)
    return req


def decide(user, request, status, alasan):
    if not can_decide(user, request):  # T2
        raise PermissionDenied("Keputusan hanya dapat diambil oleh pemilik data atau Data Steward.", code="T2")
    if request.status_permintaan != AccessRequest.Status.DIAJUKAN:
        raise BusinessRuleError("AKSES", "Permintaan ini sudah diputuskan sebelumnya.")
    if status not in (AccessRequest.Status.DISETUJUI, AccessRequest.Status.DITOLAK):
        raise BusinessRuleError("AKSES", "Pilih keputusan: Disetujui atau Ditolak.", field="status")
    if not alasan or not alasan.strip():  # T3
        raise BusinessRuleError("T3", "Alasan keputusan wajib diisi.", field="alasan")

    # T6: keputusan dan catatan audit berada dalam satu transaksi.
    # Jika pencatatan audit gagal, keputusan ikut dibatalkan (U-08).
    with transaction.atomic():
        request.status_permintaan = status
        request.alasan_keputusan = alasan.strip()
        request.pemutus = user
        request.tgl_keputusan = timezone.now()
        request.save()
        audit.record(
            user, "Putuskan akses", "ACCESS_REQUEST", request.pk,
            dataset=request.dataset.asset.kode_aset, keputusan=status, alasan=request.alasan_keputusan,
        )
        audit.emit("AccessDecided", request_id=request.pk, status=status)
    return request


def cancel(user, request):
    if request.pemohon_id != user.pk:
        raise PermissionDenied("Hanya pemohon yang dapat membatalkan permintaan.")
    if request.status_permintaan != AccessRequest.Status.DIAJUKAN:
        raise BusinessRuleError("AKSES", "Hanya permintaan yang menunggu keputusan yang dapat dibatalkan.")
    with transaction.atomic():
        request.status_permintaan = AccessRequest.Status.DIBATALKAN
        request.save(update_fields=["status_permintaan"])
        audit.record(user, "Batalkan permintaan", "ACCESS_REQUEST", request.pk)
    return request


def download_permission(user, dataset):
    """Pemeriksaan di server sebelum unduhan. Mengembalikan (boleh, alasan).

    - Dataset Terbuka: boleh.
    - Pemilik data dan Data Steward: boleh.
    - Lainnya: harus punya permintaan Unduh yang Disetujui dan belum melewati batas waktu (T7).
    """
    if dataset.asset.access_class == AccessClass.TERBUKA:
        return True, "Dataset Terbuka."
    if is_owner(user, dataset) or user.has_role(Role.DATA_STEWARD):
        return True, "Pemilik data atau Data Steward."
    approved = AccessRequest.objects.filter(
        dataset=dataset,
        pemohon=user,
        status_permintaan=AccessRequest.Status.DISETUJUI,
        jenis_akses=AccessRequest.Jenis.UNDUH,
    ).order_by("-batas_waktu_akses").first()
    if approved is None:
        return False, "Anda belum memiliki persetujuan akses untuk dataset ini."
    if approved.batas_waktu_akses < timezone.localdate():  # T7
        return False, (
            f"Masa akses Anda berakhir pada {approved.batas_waktu_akses:%d/%m/%Y}. "
            "Ajukan permintaan baru jika masih memerlukan data ini."
        )
    return True, f"Persetujuan {approved.kode} berlaku sampai {approved.batas_waktu_akses:%d/%m/%Y}."


def issue_download_token(user, dataset):
    allowed, reason = download_permission(user, dataset)
    if not allowed:
        raise PermissionDenied(reason, code="T7")
    token = signing.TimestampSigner(salt=_SIGNER_SALT).sign_object(
        {"u": user.pk, "d": dataset.pk}
    )
    audit.record(user, "Terbitkan tautan unduhan", "DATASET", dataset.pk, kode=dataset.asset.kode_aset)
    return token


def verify_download_token(user, token):
    """Mengembalikan dataset_id jika token sah, milik user ini, dan belum kedaluwarsa."""
    try:
        data = signing.TimestampSigner(salt=_SIGNER_SALT).unsign_object(
            token, max_age=settings.DOWNLOAD_LINK_MAX_AGE
        )
    except signing.SignatureExpired:
        raise PermissionDenied("Tautan unduhan sudah kedaluwarsa (berlaku 15 menit).")
    except signing.BadSignature:
        raise PermissionDenied("Tautan unduhan tidak sah.")
    if data.get("u") != user.pk:
        raise PermissionDenied("Tautan unduhan ini dibuat untuk akun lain.")
    return data["d"]
