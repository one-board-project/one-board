from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone

from .pseudonyms import generate_pseudonym


class UserManager(BaseUserManager):
    def create_user(self, email, full_name, password=None, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=email, full_name=full_name, **extra_fields)
        # A missing password is stored as unusable, which suits OAuth-only accounts.
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, full_name, password=None, **extra_fields):
        extra_fields["is_staff"] = True
        extra_fields["is_superuser"] = True
        return self.create_user(email, full_name, password, **extra_fields)

    def get_by_natural_key(self, email):
        return self.get(email=self.model.clean_email(email))


class User(AbstractBaseUser, PermissionsMixin):
    """A OneBoard account, identified by email.

    Email and full name are private: other users may only ever see the pseudonym.
    """

    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150)
    pseudonym = models.CharField(max_length=40, unique=True, editable=False)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("email"), name="unique_user_email_ci"),
        ]

    def __str__(self):
        return self.pseudonym

    @staticmethod
    def clean_email(email):
        """Emails are stored in lowercase so one address cannot have two accounts."""
        return email.strip().lower()

    def clean(self):
        super().clean()
        self.email = self.clean_email(self.email)

    def save(self, *args, **kwargs):
        self.email = self.clean_email(self.email)
        if not self.pseudonym:
            self.pseudonym = self._unused_pseudonym()
        super().save(*args, **kwargs)

    @classmethod
    def _unused_pseudonym(cls):
        while True:
            pseudonym = generate_pseudonym()
            if not cls.objects.filter(pseudonym=pseudonym).exists():
                return pseudonym


class SocialIdentity(models.Model):
    """Links an external OAuth identity to a OneBoard account."""

    class Provider(models.TextChoices):
        GOOGLE = "google", "Google"
        GITHUB = "github", "GitHub"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="social_identities",
    )
    provider = models.CharField(max_length=20, choices=Provider.choices)
    subject = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "subject"],
                name="unique_social_provider_subject",
            ),
            models.UniqueConstraint(
                fields=["user", "provider"],
                name="unique_social_user_provider",
            ),
        ]

    def __str__(self):
        return f"{self.provider}:{self.subject}"


class OneTimeToken(models.Model):
    """Single-use, expiring credential for email verification or password reset."""

    class Purpose(models.TextChoices):
        VERIFY_EMAIL = "verify_email", "Verify email"
        RESET_PASSWORD = "reset_password", "Reset password"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="one_time_tokens",
    )
    purpose = models.CharField(max_length=32, choices=Purpose.choices)
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["user", "purpose"]),
        ]

    def __str__(self):
        return f"{self.purpose}:{self.user_id}"
