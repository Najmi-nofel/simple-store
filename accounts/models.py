from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    class Role(models.TextChoices):
        MASTER = 'master', 'Master'
        KASIR = 'kasir', 'Kasir'

    first_name = None
    last_name = None
    name = models.CharField(max_length=100)
    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.KASIR)

    REQUIRED_FIELDS = ['name', 'role']

    class Meta:
        db_table = 'users'

    def get_full_name(self):
        return self.name

    def get_short_name(self):
        return self.name
