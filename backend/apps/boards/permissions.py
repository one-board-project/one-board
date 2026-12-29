from rest_framework.permissions import BasePermission


class HasVerifiedEmail(BasePermission):
    message = "Verify your email address to create a study board."

    def has_permission(self, request, view):
        return request.user.email_verified_at is not None
