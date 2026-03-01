from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'get_full_name', 'email', 'role', 'nis', 'phone', 'is_active', 'created_at')
    list_filter = ('role', 'is_active', 'created_at')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'nis', 'phone')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at', 'photo_preview')

    fieldsets = UserAdmin.fieldsets + (
        ('Library Information', {
            'fields': ('role', 'nis', 'phone', 'address', 'photo', 'photo_preview')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Library Information', {
            'classes': ('wide',),
            'fields': ('role', 'nis', 'first_name', 'last_name', 'email', 'phone', 'address', 'photo'),
        }),
    )

    def photo_preview(self, obj):
        if obj.photo:
            return format_html('<img src="{}" style="border-radius:50%; width:60px; height:60px; object-fit:cover;" />', obj.photo.url)
        return '—'
    photo_preview.short_description = 'Photo Preview'
