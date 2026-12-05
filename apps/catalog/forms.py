from django import forms

from apps.registry.models import Research
from apps.shared.geo import WILAYAH

from .models import AccessClass

FORMAT_CHOICES = [(f, f) for f in ("GeoTIFF", "Shapefile", "GeoPackage", "CSV", "NetCDF", "GeoJSON")]
CRS_CHOICES = [(c, c) for c in ("EPSG:4326", "EPSG:32748", "EPSG:32749", "EPSG:23830")]


class DateInput(forms.DateInput):
    input_type = "date"

    def __init__(self, attrs=None, format="%Y-%m-%d"):
        super().__init__(attrs, format=format)


class DatasetForm(forms.Form):
    """Form Metadata Dataset (Praktikum 11, Shell-9). Label 'WAJIB' ditampilkan di template."""

    judul = forms.CharField(max_length=200, label="Judul dataset")
    deskripsi = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), label="Abstrak / deskripsi")
    research = forms.ModelChoiceField(queryset=Research.objects.none(), label="Penelitian asal")
    kata_kunci = forms.CharField(
        max_length=200, label="Kata kunci", help_text="Pisahkan dengan titik koma, mis. mangrove; pesisir"
    )
    format = forms.ChoiceField(choices=FORMAT_CHOICES, label="Format berkas")
    sistem_koordinat = forms.ChoiceField(choices=CRS_CHOICES, label="Sistem koordinat")
    cakupan_wilayah = forms.ChoiceField(
        choices=[(w, w) for w in WILAYAH], label="Cakupan wilayah"
    )
    resolusi_spasial_m = forms.DecimalField(
        required=False, min_value=0.01, label="Resolusi spasial (m)", help_text="Kosongkan untuk data vektor/tabel"
    )
    periode_data_mulai = forms.DateField(required=False, widget=DateInput, label="Periode data mulai")
    periode_data_selesai = forms.DateField(required=False, widget=DateInput, label="Periode data selesai")
    access_class = forms.ChoiceField(
        choices=AccessClass.choices, initial=AccessClass.TERBATAS, label="Klasifikasi akses",
        help_text="Dataset baru dimulai dari Terbatas atau Rahasia; bisa dibuka setelah metadata Valid (T4).",
    )
    lisensi = forms.CharField(max_length=60, required=False, initial="CC BY 4.0", label="Lisensi")
    lineage = forms.CharField(
        required=False, widget=forms.Textarea(attrs={"rows": 2}), label="Riwayat pengolahan (lineage)"
    )
    perangkat_lunak = forms.CharField(max_length=60, required=False, label="Perangkat lunak")
    berkas = forms.FileField(required=False, label="Berkas dataset",
                             help_text="Opsional pada prototipe. Berkas disimpan di penyimpanan berkas, bukan di basis data.")

    REQUIRED = {"judul", "deskripsi", "research", "kata_kunci", "format", "sistem_koordinat",
                "cakupan_wilayah", "access_class"}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        qs = Research.objects.select_related("project")
        if user is not None and user.researcher_id and not user.is_steward:
            qs = qs.filter(members=user.researcher)
        self.fields["research"].queryset = qs
        for name, field in self.fields.items():
            field.error_messages["required"] = "Kolom ini wajib diisi."
            field.widget.attrs.setdefault("class", "input")


class AccessClassForm(forms.Form):
    access_class = forms.ChoiceField(choices=AccessClass.choices, label="Klasifikasi akses")
