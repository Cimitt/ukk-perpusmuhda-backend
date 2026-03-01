from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'Admin', 'Admin'
        STAFF = 'Petugas', 'Staff'
        MEMBER = 'Anggota', 'Member'

    role = models.CharField(max_length=10, choices=Role.choices,)
    nis = models.CharField(max_length=20, unique=True, null=True, blank=True, help_text='Student/Member ID')
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    photo = models.ImageField(upload_to='profiles/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-created_at']

    def __str__(self):
        name = self.get_full_name()
        return f"{name} ({self.role})" if name else f"{self.username} ({self.role})"

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN

    @property
    def is_staff_member(self):
        return self.role == self.Role.STAFF

    @property
    def is_member(self):
        return self.role == self.Role.MEMBER
