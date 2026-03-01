from django.db import models
from django.conf import settings
from django.core.validators import FileExtensionValidator


def review_image_path(instance, filename):
    return f'reviews/{instance.user.id}/{filename}'


def review_video_path(instance, filename):
    return f'reviews/videos/{instance.user.id}/{filename}'


class BookReview(models.Model):
    """Instagram-style book review with photo/video."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='feed_reviews'
    )
    book = models.ForeignKey(
        'books.Book', on_delete=models.CASCADE, related_name='feed_reviews'
    )
    caption = models.TextField(help_text='Review text / caption')
    rating = models.PositiveSmallIntegerField(
        choices=[(i, str(i)) for i in range(1, 6)], default=5
    )
    
    # Media files
    image = models.ImageField(
        upload_to=review_image_path, null=True, blank=True,
        validators=[FileExtensionValidator(['jpg', 'jpeg', 'png', 'gif', 'webp'])]
    )
    video = models.FileField(
        upload_to=review_video_path, null=True, blank=True,
        validators=[FileExtensionValidator(['mp4', 'mov', 'avi', 'mkv'])]
    )
    
    # Video metadata
    video_thumbnail = models.ImageField(
        upload_to='reviews/thumbnails/', null=True, blank=True
    )
    video_duration = models.IntegerField(null=True, blank=True, help_text='Duration in seconds')
    
    # Stats
    likes_count = models.PositiveIntegerField(default=0)
    comments_count = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Book Review (Feed)'
        verbose_name_plural = 'Book Reviews (Feed)'
        ordering = ['-created_at']
        unique_together = ('user', 'book')

    def __str__(self):
        return f"{self.user.username} → {self.book.title} ({self.rating}★)"

    @property
    def media_type(self):
        if self.video:
            return 'video'
        if self.image:
            return 'image'
        return 'text'


class ReviewLike(models.Model):
    """Like on a book review."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='review_likes'
    )
    review = models.ForeignKey(
        BookReview, on_delete=models.CASCADE, related_name='likes'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Review Like'
        verbose_name_plural = 'Review Likes'
        unique_together = ('user', 'review')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} ♥ {self.review.id}"


class ReviewComment(models.Model):
    """Comment on a book review."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='review_comments'
    )
    review = models.ForeignKey(
        BookReview, on_delete=models.CASCADE, related_name='comments'
    )
    comment = models.TextField()
    parent = models.ForeignKey(
        'self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Review Comment'
        verbose_name_plural = 'Review Comments'
        ordering = ['created_at']

    def __str__(self):
        return f"{self.user.username} → Review#{self.review.id}"


class UserFollow(models.Model):
    """User follow relationship."""
    follower = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='following'
    )
    following = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='followers'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'User Follow'
        verbose_name_plural = 'User Follows'
        unique_together = ('follower', 'following')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.follower.username} → {self.following.username}"

    def save(self, *args, **kwargs):
        if self.follower == self.following:
            raise ValueError('Users cannot follow themselves.')
        super().save(*args, **kwargs)


class Notification(models.Model):
    """User notifications for social interactions."""
    
    class Type(models.TextChoices):
        LIKE = 'like', 'Like'
        COMMENT = 'comment', 'Comment'
        FOLLOW = 'follow', 'Follow'
        REPLY = 'reply', 'Reply'

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_notifications'
    )
    notification_type = models.CharField(max_length=10, choices=Type.choices)
    review = models.ForeignKey(
        BookReview, on_delete=models.CASCADE, null=True, blank=True
    )
    comment = models.ForeignKey(
        ReviewComment, on_delete=models.CASCADE, null=True, blank=True
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.sender.username} → {self.recipient.username} ({self.notification_type})"
