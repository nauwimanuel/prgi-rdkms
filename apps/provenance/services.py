"""Facade modul Provenans (C6). Aturan T5: setiap perubahan dataset tercatat asal-usulnya."""
from .models import ProvenanceEvent


def record_event(dataset, user, kegiatan, sumber="", perangkat_lunak="", derived_from=None, waktu=None):
    kwargs = dict(
        dataset=dataset,
        pelaku=user,
        kegiatan=kegiatan,
        sumber=sumber,
        perangkat_lunak=perangkat_lunak,
        derived_from=derived_from,
    )
    if waktu is not None:
        kwargs["waktu"] = waktu
    event = ProvenanceEvent.objects.create(**kwargs)
    if not event.kode_kejadian:
        event.kode_kejadian = f"E-{event.pk:03d}"
        event.save(update_fields=["kode_kejadian"])
    return event


def history(dataset):
    return dataset.provenance_events.select_related(
        "pelaku__researcher", "derived_from__asset"
    ).order_by("waktu", "id")


def sources(dataset):
    """Dataset sumber (dataset ini diturunkan dari ...)."""
    from apps.catalog.models import Dataset

    ids = dataset.provenance_events.exclude(derived_from=None).values_list("derived_from", flat=True)
    return Dataset.objects.filter(pk__in=ids).select_related("asset")


def derivatives(dataset):
    """Dataset turunan (dataset lain yang diturunkan dari dataset ini)."""
    from apps.catalog.models import Dataset

    ids = dataset.derived_events.values_list("dataset", flat=True)
    return Dataset.objects.filter(pk__in=ids).exclude(pk=dataset.pk).select_related("asset")
