from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import OneTimeToken, SocialIdentity, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ["-created_at"]
    list_display = ["pseudonym", "email", "full_name", "is_staff", "created_at"]
    list_filter = ["is_staff", "is_active"]
    search_fields = ["pseudonym", "email", "full_name"]
    readonly_fields = ["pseudonym", "last_login", "created_at"]
    fieldsets = [
        (None, {"fields": ["email", "password"]}),
        ("Profile", {"fields": ["full_name", "pseudonym", "email_verified_at"]}),
        (
            "Permissions",
            {"fields": ["is_active", "is_staff", "is_superuser", "groups", "user_permissions"]},
        ),
        ("Dates", {"fields": ["last_login", "created_at"]}),
    ]
    add_fieldsets = [
        (None, {"fields": ["email", "full_name", "usable_password", "password1", "password2"]}),
    ]


@admin.register(SocialIdentity)
class SocialIdentityAdmin(admin.ModelAdmin):
    list_display = ["user", "provider", "subject", "created_at"]
    list_filter = ["provider"]
    search_fields = ["user__pseudonym", "subject"]
    readonly_fields = ["created_at"]


@admin.register(OneTimeToken)
class OneTimeTokenAdmin(admin.ModelAdmin):
    list_display = ["user", "purpose", "created_at", "expires_at", "used_at"]
    list_filter = ["purpose"]
    search_fields = ["user__pseudonym", "user__email"]
    readonly_fields = ["user", "purpose", "token_hash", "created_at", "expires_at", "used_at"]

    def has_add_permission(self, request):
        return False
