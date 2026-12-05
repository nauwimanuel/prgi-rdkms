from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .models import Role, UserAccount

DEMO_ACCOUNTS = [
    ("bayu", "Peneliti, pemilik D-001, D-005, D-007"),
    ("agus", "Peneliti, pemohon akses"),
    ("dimas", "Peneliti, akses D-003 sudah kedaluwarsa"),
    ("steward", "Data Steward"),
    ("koordinator", "Koordinator Riset"),
    ("pimpinan", "Pimpinan"),
    ("admin", "Administrator"),
]


class LoginView(auth_views.LoginView):
    template_name = "identity/login.html"
    redirect_authenticated_user = True
    extra_context = {"demo_accounts": DEMO_ACCOUNTS}


@login_required
def users(request):
    if not request.user.has_role(Role.ADMINISTRATOR):
        raise PermissionDenied("Halaman administrasi khusus Administrator.")
    rows = UserAccount.objects.select_related("researcher__unit").prefetch_related("userrole_set__role").order_by("username")
    return render(request, "identity/users.html", {"rows": rows})


@login_required
def notifications(request):
    items = request.user.notifications.all()[:50]
    response = render(request, "identity/notifications.html", {"items": items})
    request.user.notifications.filter(dibaca=False).update(dibaca=True)
    return response


@require_POST
def logout_view(request):
    from django.contrib.auth import logout
    logout(request)
    return redirect("identity:login")
