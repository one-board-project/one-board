from django.contrib import admin

from .models import Board, BoardMembership


class BoardMembershipInline(admin.TabularInline):
    model = BoardMembership
    fields = ["user", "is_active", "joined_at"]
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Board)
class BoardAdmin(admin.ModelAdmin):
    """Boards are created, joined and ended through the API, which applies the rules."""

    ordering = ["-created_at"]
    list_display = ["course_code", "topic", "creator", "created_at", "ended_at"]
    list_filter = [("ended_at", admin.EmptyFieldListFilter)]
    list_select_related = ["creator"]
    search_fields = ["course_code", "topic", "token", "creator__pseudonym"]
    fields = ["course_code", "topic", "creator", "token", "created_at", "ended_at"]
    readonly_fields = ["creator", "token", "created_at", "ended_at"]
    inlines = [BoardMembershipInline]

    def has_add_permission(self, request):
        return False
