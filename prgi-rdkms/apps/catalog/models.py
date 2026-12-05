"""
C4 Katalog Aset Riset.
Supertype RESEARCH_ASSET dengan subtype DATASET dan RESEARCH_OUTPUT
(total specialization, disjoint), DATASET_OUTPUT, dan CONTRIBUTION.
"""
from django.db import models
from django.db.models import F, Q


class AccessClass(models.TextChoices):
    TERBUKA = "Terbuka", "Terbuka"
    TERBATAS = "Terbatas", "Terbatas"
    RAHASIA = "Rahasia", "Rahasia"


class ResearchAsset(models.Model):
    class Tipe(models.TextChoices):
        DATASET = "Dataset", "Dataset"
        OUTPUT = "Output", "Hasil karya"

    kode_aset = models.CharField(max_length=20, unique=True)
    judul = models.CharField(max_length=200)
    deskripsi = models.TextField(blank=True)
    tanggal = models.DateField()
    access_class = models.CharField(max_length=10, choices=AccessClass.choices)
    lisensi = models.CharField(max_length=60, blank=True)
    tipe_aset = models.CharField(max_length=10, choices=Tipe.choices)
    research = models.ForeignKey(
        "registry.Research", on_delete=models.PROTECT, related_name="assets"
    )
    owner = models.ForeignKey(
        "registry.Researcher", on_delete=models.PROTECT, related_name="owned_assets"
    )
    dibuat_pada = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "research_asset"
        ordering = ["kode_aset"]

    def __str__(self):
        return f"{self.kode_aset} {self.judul}"

    @property
    def is_dataset(self):
        return self.tipe_aset == self.Tipe.DATASET


class Dataset(models.Model):
    asset = models.OneToOneField(
        ResearchAsset, primary_key=True, on_delete=models.CASCADE, related_name="dataset"
    )
    format = models.CharField(max_length=30)
    ukuran_file_mb = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    url_penyimpanan = models.CharField(max_length=255, blank=True)
    sistem_koordinat = models.CharField(max_length=20, blank=True)
    cakupan_wilayah = models.CharField(max_length=120, blank=True)
    # Pada rancangan, cakupan wilayah bertipe GEOMETRY (PostGIS). Prototipe
    # menyimpannya sebagai kotak batas (bounding box) agar tidak butuh PostGIS.
    bbox_min_lon = models.FloatField(null=True, blank=True)
    bbox_min_lat = models.FloatField(null=True, blank=True)
    bbox_max_lon = models.FloatField(null=True, blank=True)
    bbox_max_lat = models.FloatField(null=True, blank=True)
    resolusi_spasial_m = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    periode_data_mulai = models.DateField(null=True, blank=True)
    periode_data_selesai = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "dataset"
        constraints = [
            models.CheckConstraint(
                condition=Q(resolusi_spasial_m__isnull=True) | Q(resolusi_spasial_m__gt=0),
                name="dataset_resolusi_gt_0",
            ),
            models.CheckConstraint(
                condition=Q(periode_data_selesai__isnull=True)
                | Q(periode_data_mulai__isnull=True)
                | Q(periode_data_selesai__gte=F("periode_data_mulai")),
                name="dataset_periode",
            ),
        ]

    def __str__(self):
        return str(self.asset)


class ResearchOutput(models.Model):
    asset = models.OneToOneField(
        ResearchAsset, primary_key=True, on_delete=models.CASCADE, related_name="output"
    )
    jenis_output = models.CharField(max_length=40)
    doi_url = models.CharField(max_length=200, blank=True)
    tahun_terbit = models.PositiveSmallIntegerField(null=True, blank=True)
    indeks = models.CharField(max_length=40, blank=True)
    datasets = models.ManyToManyField(Dataset, through="DatasetOutput", related_name="outputs")
    contributors = models.ManyToManyField(
        "registry.Researcher", through="Contribution", related_name="outputs"
    )

    class Meta:
        db_table = "research_output"

    def __str__(self):
        return str(self.asset)


class DatasetOutput(models.Model):
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE)
    output = models.ForeignKey(ResearchOutput, on_delete=models.CASCADE)
    jenis_tautan = models.CharField(max_length=40, default="Digunakan dalam")

    class Meta:
        db_table = "dataset_output"
        constraints = [
            models.UniqueConstraint(fields=["dataset", "output"], name="uniq_dataset_output")
        ]


class Contribution(models.Model):
    output = models.ForeignKey(ResearchOutput, on_delete=models.CASCADE)
    researcher = models.ForeignKey("registry.Researcher", on_delete=models.PROTECT)
    urutan = models.PositiveSmallIntegerField()
    jenis_kontribusi = models.CharField(max_length=40, default="Penulis")

    class Meta:
        db_table = "contribution"
        ordering = ["urutan"]
        constraints = [
            models.UniqueConstraint(fields=["output", "researcher"], name="uniq_contribution")
        ]
