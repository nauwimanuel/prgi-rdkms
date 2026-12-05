"""Utilitas spasial sederhana (pengganti fungsi PostGIS pada prototipe)."""

# Wilayah yang bisa dipilih pada filter pencarian: (min_lon, min_lat, max_lon, max_lat)
WILAYAH = {
    "Pantai Utara Jawa Barat": (106.6, -6.6, 108.9, -5.8),
    "Pesisir Utara Jawa": (105.8, -7.0, 114.6, -5.8),
    "Jawa Barat": (106.3, -7.9, 108.9, -5.8),
    "Kabupaten Bogor": (106.4, -6.8, 107.2, -6.3),
    "Jakarta": (106.6, -6.4, 107.0, -6.0),
}


def bbox_overlap_q(prefix, bbox):
    """Q filter: kotak batas dataset beririsan dengan kotak batas wilayah."""
    from django.db.models import Q

    min_lon, min_lat, max_lon, max_lat = bbox
    return Q(
        **{
            f"{prefix}bbox_min_lon__lte": max_lon,
            f"{prefix}bbox_max_lon__gte": min_lon,
            f"{prefix}bbox_min_lat__lte": max_lat,
            f"{prefix}bbox_max_lat__gte": min_lat,
        }
    )
