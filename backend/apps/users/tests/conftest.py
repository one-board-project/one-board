import pytest
from django.core import mail


@pytest.fixture(autouse=True)
def locmem_email(settings):
    settings.MAILERS = {
        "default": {
            "BACKEND": "django.core.mail.backends.locmem.EmailBackend",
        },
    }
    mail.outbox = []
    yield
    mail.outbox = []
