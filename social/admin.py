from django.contrib import admin
from django.utils.html import format_html
from .models import BookReview, ReviewLike, ReviewComment, UserFollow, Notification


@admin.register(BookReview)
class BookReviewAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'user', 'book_title', 'rating_stars', 'media_preview',
        'likes_count', 'comments_count', 'created_at'
    )
    list_filter = ('rating', 'created_at')
    search_fields = ('user__username', 'book__title', 'caption')
    readonly_fields = ('likes_count', 'comments_count', 'video_duration', 'created_at', 'updated_at', 'media_large_preview')
    list_per_page = 25

    fieldsets = (
        ('Review Info', {
            'fields': ('user', 'book', 'caption', 'rating')
        }),
        ('Media', {
            'fields': ('image', 'video', 'video_thumbnail', 'video_duration', 'media_large_preview')
        }),
        ('Stats', {
            'fields': ('likes_count', 'comments_count')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def book_title(self, obj):
        return obj.book.title
    book_title.short_description = 'Book'

    def rating_stars(self, obj):
        return '★' * obj.rating + '☆' * (5 - obj.rating)
    rating_stars.short_description = 'Rating'

    def media_preview(self, obj):
        if obj.video:
            return format_html('<span style="color:red;">🎥 Video</span>')
        if obj.image:
            return format_html('<img src="{}" height="40" style="border-radius:4px;" />', obj.image.url)
        return '📝 Text only'
    media_preview.short_description = 'Media'

    def media_large_preview(self, obj):
        if obj.video and obj.video_thumbnail:
            return format_html(
                '<div><img src="{}" style="max-height:200px;border-radius:8px;" /><br><small>🎥 Video ({} sec)</small></div>',
                obj.video_thumbnail.url, obj.video_duration or '?'
            )
        if obj.image:
            return format_html('<img src="{}" style="max-height:300px;border-radius:8px;" />', obj.image.url)
        return '—'
    media_large_preview.short_description = 'Media Preview'


@admin.register(ReviewLike)
class ReviewLikeAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'review_id', 'review_user', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'review__user__username')
    readonly_fields = ('created_at',)

    def review_user(self, obj):
        return obj.review.user.username
    review_user.short_description = 'Review Author'


@admin.register(ReviewComment)
class ReviewCommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'review_id', 'comment_preview', 'parent', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'comment')
    readonly_fields = ('created_at', 'updated_at')

    def comment_preview(self, obj):
        return obj.comment[:60] + '...' if len(obj.comment) > 60 else obj.comment
    comment_preview.short_description = 'Comment'


@admin.register(UserFollow)
class UserFollowAdmin(admin.ModelAdmin):
    list_display = ('id', 'follower', 'following', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('follower__username', 'following__username')
    readonly_fields = ('created_at',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('id', 'recipient', 'sender', 'notification_type', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('recipient__username', 'sender__username')
    readonly_fields = ('created_at',)
    list_per_page = 50

    actions = ['mark_as_read']

    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
    mark_as_read.short_description = 'Mark selected as read'
