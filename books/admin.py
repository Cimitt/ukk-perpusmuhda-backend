from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Book, FavoriteBook, BookReview


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'book_count', 'created_at')
    search_fields = ('name',)
    ordering = ('name',)

    def book_count(self, obj):
        count = obj.books.count()
        return format_html('<b>{}</b>', count)
    book_count.short_description = 'Books'


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = (
        'cover_thumbnail', 'title', 'author', 'category',
        'year_published', 'stock', 'available_stock_display',
        'status_badge', 'barcode_preview', 'created_at'
    )
    list_filter = ('status', 'category', 'year_published')
    search_fields = ('title', 'author', 'isbn', 'barcode_number', 'publisher')
    readonly_fields = ('barcode_number', 'barcode_image', 'barcode_preview_large', 'cover_thumbnail_large', 'created_at', 'updated_at')
    ordering = ('title',)
    list_per_page = 25

    fieldsets = (
        ('Book Information', {
            'fields': ('title', 'author', 'category', 'publisher', 'year_published', 'isbn', 'description')
        }),
        ('Stock & Status', {
            'fields': ('stock', 'status', 'cover_image', 'cover_thumbnail_large')
        }),
        ('Barcode', {
            'fields': ('barcode_number', 'barcode_image', 'barcode_preview_large'),
            'description': 'Barcode is auto-generated on save.'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def cover_thumbnail(self, obj):
        if obj.cover_image:
            return format_html('<img src="{}" style="width:40px;height:55px;object-fit:cover;border-radius:3px;" />', obj.cover_image.url)
        return '—'
    cover_thumbnail.short_description = ''

    def cover_thumbnail_large(self, obj):
        if obj.cover_image:
            return format_html('<img src="{}" style="max-height:200px;border-radius:5px;" />', obj.cover_image.url)
        return '—'
    cover_thumbnail_large.short_description = 'Cover Preview'

    def barcode_preview(self, obj):
        if obj.barcode_image:
            return format_html('<img src="{}" height="35" />', obj.barcode_image.url)
        return obj.barcode_number or '—'
    barcode_preview.short_description = 'Barcode'

    def barcode_preview_large(self, obj):
        if obj.barcode_image:
            return format_html('<img src="{}" height="80" />', obj.barcode_image.url)
        return '—'
    barcode_preview_large.short_description = 'Barcode Preview'

    def status_badge(self, obj):
        color = 'green' if obj.status == 'available' else 'red'
        return format_html(
            '<span style="color:{};font-weight:bold;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'

    def available_stock_display(self, obj):
        av = obj.available_stock
        total = obj.stock
        color = 'green' if av > 0 else 'red'
        return format_html('<span style="color:{};">{}/{}</span>', color, av, total)
    available_stock_display.short_description = 'Available'


@admin.register(FavoriteBook)
class FavoriteBookAdmin(admin.ModelAdmin):
    list_display = ('user', 'book', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'book__title')
    readonly_fields = ('created_at',)


@admin.register(BookReview)
class BookReviewAdmin(admin.ModelAdmin):
    list_display = ('user', 'book', 'rating_stars', 'review_preview', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('user__username', 'book__title', 'review')
    readonly_fields = ('created_at', 'updated_at')

    def rating_stars(self, obj):
        return '★' * obj.rating + '☆' * (5 - obj.rating)
    rating_stars.short_description = 'Rating'

    def review_preview(self, obj):
        return obj.review[:80] + '...' if len(obj.review) > 80 else obj.review
    review_preview.short_description = 'Review'
