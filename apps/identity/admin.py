from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Role, UserAccount, UserRole


class UserRoleInline(admin.TabularInline):
    model = UserRole
    extra = 0


@admin.register(UserAccount)
class UserAccountAdmin(UserAdmin):
    inlines = [UserRoleInline]
    fieldsets = UserAdmin.fieldsets + (("PRGI-RDKMS", {"fields": ("researcher", "status_akun")}),)
    list_display = ("username", "display_name", "status_akun")


admin.site.register(Role)
