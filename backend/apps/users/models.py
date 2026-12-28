from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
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
