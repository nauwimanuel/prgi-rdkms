"""
C2 Registri Peneliti & Unit dan C3 Proyek, Penelitian & Pendanaan.
Nama tabel dan atribut mengikuti model relasional Tugas 4 (Subbab 3.6).
"""
from django.db import models
from django.db.models import F, Q


def periode_valid(prefix=""):
    """Aturan domain Tugas 4: tgl_selesai >= tgl_mulai, tgl_selesai boleh kosong."""
    return Q(**{f"{prefix}tgl_selesai__isnull": True}) | Q(
        **{f"{prefix}tgl_selesai__gte": F(f"{prefix}tgl_mulai")}
    )


class Unit(models.Model):
    kode_unit = models.CharField(max_length=20, unique=True)
    nama_unit = models.CharField(max_length=120)

    class Meta:
        db_table = "unit"
        ordering = ["nama_unit"]

    def __str__(self):
        return self.nama_unit


class Researcher(models.Model):
    nip = models.CharField(max_length=18, unique=True, null=True, blank=True)
    nama_lengkap = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    orcid_id = models.CharField(max_length=19, unique=True, null=True, blank=True)
    jabatan_fungsional = models.CharField(max_length=80, blank=True)
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="researchers")

    class Meta:
        db_table = "researcher"
        ordering = ["nama_lengkap"]

    def __str__(self):
        return self.nama_lengkap


class ResearcherExpertise(models.Model):
    researcher = models.ForeignKey(Researcher, on_delete=models.CASCADE, related_name="expertise")
    bidang_keahlian = models.CharField(max_length=80)

    class Meta:
        db_table = "researcher_expertise"
        constraints = [
            models.UniqueConstraint(fields=["researcher", "bidang_keahlian"], name="uniq_expertise")
        ]


class Project(models.Model):
    kode_proyek = models.CharField(max_length=20, unique=True)
    judul = models.CharField(max_length=200)
    deskripsi = models.TextField(blank=True)
    tgl_mulai = models.DateField()
    tgl_selesai = models.DateField(null=True, blank=True)
    status_proyek = models.CharField(max_length=20, default="Berjalan")
    members = models.ManyToManyField(Researcher, through="ProjectMember", related_name="projects")

    class Meta:
        db_table = "project"
        ordering = ["kode_proyek"]
        constraints = [models.CheckConstraint(condition=periode_valid(), name="project_periode")]

    def __str__(self):
        return f"{self.kode_proyek} {self.judul}"

    @property
    def durasi_bulan(self):
        """Atribut turunan [durasi_bulan]: dihitung, tidak disimpan (Tugas 4, 3.5)."""
        if not self.tgl_selesai:
            return None
        return (self.tgl_selesai.year - self.tgl_mulai.year) * 12 + (
            self.tgl_selesai.month - self.tgl_mulai.month
        )


class ProjectMember(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    researcher = models.ForeignKey(Researcher, on_delete=models.PROTECT)
    peran_dalam_proyek = models.CharField(max_length=40)

    class Meta:
        db_table = "project_member"
        constraints = [
            models.UniqueConstraint(fields=["project", "researcher"], name="uniq_project_member")
        ]


class Research(models.Model):
    kode_penelitian = models.CharField(max_length=20, unique=True)
    judul = models.CharField(max_length=200)
    abstrak = models.TextField(blank=True)
    status_penelitian = models.CharField(max_length=20, default="Berjalan")
    tgl_mulai = models.DateField()
    tgl_selesai = models.DateField(null=True, blank=True)
    tkt = models.PositiveSmallIntegerField(null=True, blank=True)
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="researches")
    members = models.ManyToManyField(Researcher, through="ResearchMember", related_name="researches")

    class Meta:
        db_table = "research"
        ordering = ["kode_penelitian"]
        constraints = [
            models.CheckConstraint(condition=periode_valid(), name="research_periode"),
            models.CheckConstraint(
                condition=Q(tkt__isnull=True) | Q(tkt__gte=1, tkt__lte=9), name="research_tkt_1_9"
            ),
        ]

    def __str__(self):
        return f"{self.kode_penelitian} {self.judul}"

    def topik_list(self):
        return [t.topik for t in self.topics.all()]


class ResearchTopic(models.Model):
    research = models.ForeignKey(Research, on_delete=models.CASCADE, related_name="topics")
    topik = models.CharField(max_length=60)

    class Meta:
        db_table = "research_topic"
        constraints = [models.UniqueConstraint(fields=["research", "topik"], name="uniq_topic")]


class ResearchMember(models.Model):
    research = models.ForeignKey(Research, on_delete=models.CASCADE)
    researcher = models.ForeignKey(Researcher, on_delete=models.PROTECT)
    peran_dalam_penelitian = models.CharField(max_length=40)

    class Meta:
        db_table = "research_member"
        constraints = [
            models.UniqueConstraint(fields=["research", "researcher"], name="uniq_research_member")
        ]


class Funding(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="fundings")
    skema = models.CharField(max_length=60)
    pemberi_dana = models.CharField(max_length=80)
    nomor_kontrak = models.CharField(max_length=40, unique=True, null=True, blank=True)
    nilai_dana = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    tgl_mulai = models.DateField()
    tgl_selesai = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "funding"
        constraints = [
            models.CheckConstraint(condition=periode_valid(), name="funding_periode"),
            models.CheckConstraint(
                condition=Q(nilai_dana__isnull=True) | Q(nilai_dana__gte=0), name="funding_nilai_ge_0"
            ),
        ]


class PartnerInstitution(models.Model):
    nama_institusi = models.CharField(max_length=120)
    jenis_institusi = models.CharField(max_length=40)
    negara = models.CharField(max_length=60)

    class Meta:
        db_table = "partner_institution"

    def __str__(self):
        return self.nama_institusi


class Collaboration(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="collaborations")
    institution = models.ForeignKey(PartnerInstitution, on_delete=models.PROTECT)
    tgl_mulai = models.DateField()
    tgl_selesai = models.DateField(null=True, blank=True)
    peran_mitra = models.CharField(max_length=80)
    nomor_pks = models.CharField(max_length=40, blank=True)

    class Meta:
        db_table = "collaboration"
        constraints = [
            models.UniqueConstraint(
                fields=["project", "institution", "tgl_mulai"], name="uniq_collaboration"
            ),
            models.CheckConstraint(condition=periode_valid(), name="collaboration_periode"),
        ]
