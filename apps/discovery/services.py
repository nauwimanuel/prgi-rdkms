"""
C8 Pencarian & Penelusuran dan C9 Rekomendasi.
Modul ini hanya membaca data milik modul lain dan tidak pernah mengubahnya.
"""
from django.db.models import OuterRef, Q

from apps.catalog.models import ResearchAsset
from apps.curation.models import Metadata
from apps.identity.models import Role
from apps.provenance import services as provenance
from apps.shared.geo import WILAYAH, bbox_overlap_q


def _latest_valid_subquery():
    latest = Metadata.objects.filter(asset=OuterRef("pk")).order_by("-versi_skema")
    return latest.values("status_validasi")[:1]


def visible_assets(user):
    """Aset yang boleh muncul di pencarian untuk pengguna ini.

    Aset dengan metadata terbaru Valid tampil bagi semua pengguna (deskripsinya
    boleh dilihat; berkasnya tetap dijaga C7). Aset yang belum Valid hanya
    tampil bagi pemiliknya dan Data Steward.
    """
    from django.db.models import Subquery

    qs = ResearchAsset.objects.select_related("owner__unit", "research__project", "dataset").annotate(
        status_meta=Subquery(_latest_valid_subquery())
    )
    if user.has_role(Role.DATA_STEWARD):
        return qs
    cond = Q(status_meta=Metadata.Status.VALID)
    if user.researcher_id:
        cond |= Q(owner_id=user.researcher_id)
    return qs.filter(cond)


def search(user, q="", access_class="", tipe="", topik="", wilayah="", periode_mulai=None, periode_selesai=None):
    qs = visible_assets(user)
    if q:
        terms = q.split()
        for term in terms:
            qs = qs.filter(
                Q(judul__icontains=term)
                | Q(deskripsi__icontains=term)
                | Q(kode_aset__iexact=term)
                | Q(research__topics__topik__icontains=term)
                | Q(owner__nama_lengkap__icontains=term)
                | Q(metadata_versions__fields__nilai__icontains=term)
            )
    if access_class:
        qs = qs.filter(access_class=access_class)
    if tipe:
        qs = qs.filter(tipe_aset=tipe)
    if topik:
        qs = qs.filter(research__topics__topik__iexact=topik)
    if wilayah and wilayah in WILAYAH:
        qs = qs.filter(bbox_overlap_q("dataset__", WILAYAH[wilayah]))
    if periode_mulai:
        qs = qs.filter(
            Q(dataset__periode_data_selesai__isnull=True) | Q(dataset__periode_data_selesai__gte=periode_mulai)
        )
    if periode_selesai:
        qs = qs.filter(
            Q(dataset__periode_data_mulai__isnull=True) | Q(dataset__periode_data_mulai__lte=periode_selesai)
        )
    return qs.distinct().order_by("kode_aset")


def all_topics():
    from apps.registry.models import ResearchTopic

    return sorted(set(ResearchTopic.objects.values_list("topik", flat=True)))


def relationships(asset):
    """Hubungan tercatat (Connect): penelitian, proyek, hasil karya, sumber & turunan."""
    rel = {
        "research": asset.research,
        "project": asset.research.project,
        "members": asset.research.researchmember_set.select_related("researcher"),
        "topics": asset.research.topik_list(),
        "outputs": [],
        "datasets": [],
        "sources": [],
        "derivatives": [],
    }
    if asset.is_dataset:
        ds = asset.dataset
        rel["outputs"] = [o.asset for o in ds.outputs.select_related("asset")]
        rel["sources"] = [d.asset for d in provenance.sources(ds)]
        rel["derivatives"] = [d.asset for d in provenance.derivatives(ds)]
    else:
        rel["datasets"] = [d.asset for d in asset.output.datasets.select_related("asset")]
    return rel


def recommend(user, asset, limit=5):
    """Saran aset terkait beserta alasannya (dapat dijelaskan, bukan keputusan ilmiah)."""
    candidates = visible_assets(user).exclude(pk=asset.pk)
    topics = set(asset.research.topik_list())
    rel = relationships(asset)
    linked = {a.pk for a in rel["outputs"] + rel["datasets"] + rel["sources"] + rel["derivatives"]}
    scored = []
    for other in candidates.prefetch_related("research__topics"):
        reasons, score = [], 0
        if other.pk in linked:
            reasons.append("tertaut langsung (provenans atau hasil karya)")
            score += 3
        if other.research_id == asset.research_id:
            reasons.append(f"berasal dari penelitian yang sama ({asset.research.kode_penelitian})")
            score += 2
        shared = topics & {t.topik for t in other.research.topics.all()}
        if shared:
            reasons.append("topik sama: " + ", ".join(sorted(shared)))
            score += len(shared)
        if other.owner_id == asset.owner_id and score:
            reasons.append("pemilik data sama")
            score += 0.5
        if score:
            scored.append((score, other, reasons))
    scored.sort(key=lambda x: (-x[0], x[1].kode_aset))
    return [(o, r) for _, o, r in scored[:limit]]
