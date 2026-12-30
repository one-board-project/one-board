from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    path("register/", views.register, name="auth-register"),
    path("login/", views.login, name="auth-login"),
    path("google/", views.google_auth, name="auth-google"),
    path("token/refresh/", TokenRefreshView.as_view(), name="auth-token-refresh"),
    path("email/verify/", views.verify_email, name="auth-email-verify"),
    path("email/resend/", views.resend_verification_email, name="auth-email-resend"),
    path("password/forgot/", views.password_forgot, name="auth-password-forgot"),
    path("password/reset/", views.password_reset, name="auth-password-reset"),
    path("me/", views.me, name="auth-me"),
    path("logout/", views.logout, name="auth-logout"),
]
