from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import render

from apps.identity.models import Role

from .models import AuditLog


@login_required
def audit_list(request):
    if not request.user.has_role(Role.ADMINISTRATOR, Role.DATA_STEWARD):
        raise PermissionDenied("Audit aktivitas hanya untuk Administrator dan Data Steward.")
    qs = AuditLog.objects.select_related("user__researcher")
    aksi = request.GET.get("aksi", "")
    if aksi:
        qs = qs.filter(aksi=aksi)
    page = Paginator(qs, 25).get_page(request.GET.get("page"))
    actions = sorted(set(AuditLog.objects.values_list("aksi", flat=True)))
    return render(request, "audit/list.html", {"page": page, "aksi": aksi, "actions": actions})
