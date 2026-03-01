from rest_framework import serializers
from django.contrib.auth import get_user_model
from social.models import BookReview, ReviewLike, ReviewComment, UserFollow, Notification
from api.books.serializers import BookListSerializer

User = get_user_model()


class UserMiniSerializer(serializers.ModelSerializer):
    """Minimal user info for nested serialization."""
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ('id', 'username', 'full_name', 'photo')

    def get_full_name(self, obj):
        return obj.get_full_name()


class ReviewCommentSerializer(serializers.ModelSerializer):
    user = UserMiniSerializer(read_only=True)
    replies_count = serializers.SerializerMethodField()

    class Meta:
        model = ReviewComment
        fields = ('id', 'user', 'review', 'comment', 'parent', 'replies_count', 'created_at', 'updated_at')
        read_only_fields = ('id', 'user', 'created_at', 'updated_at')

    def get_replies_count(self, obj):
        return obj.replies.count()


class BookReviewListSerializer(serializers.ModelSerializer):
    """Lightweight review for feed list."""
    user = UserMiniSerializer(read_only=True)
    book = BookListSerializer(read_only=True)
    is_liked = serializers.SerializerMethodField()
    media_type = serializers.CharField(read_only=True)

    class Meta:
        model = BookReview
        fields = (
            'id', 'user', 'book', 'caption', 'rating', 'image', 'video', 'video_thumbnail',
            'video_duration', 'media_type', 'likes_count', 'comments_count', 'is_liked', 'created_at'
        )

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.likes.filter(user=request.user).exists()
        return False


class BookReviewDetailSerializer(serializers.ModelSerializer):
    """Full review detail with comments."""
    user = UserMiniSerializer(read_only=True)
    book = BookListSerializer(read_only=True)
    is_liked = serializers.SerializerMethodField()
    media_type = serializers.CharField(read_only=True)
    comments = serializers.SerializerMethodField()

    class Meta:
        model = BookReview
        fields = (
            'id', 'user', 'book', 'caption', 'rating', 'image', 'video', 'video_thumbnail',
            'video_duration', 'media_type', 'likes_count', 'comments_count', 'is_liked',
            'comments', 'created_at', 'updated_at'
        )

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.likes.filter(user=request.user).exists()
        return False

    def get_comments(self, obj):
        # Return top-level comments only (not replies)
        comments = obj.comments.filter(parent__isnull=True).select_related('user')[:10]
        return ReviewCommentSerializer(comments, many=True, context=self.context).data


class BookReviewWriteSerializer(serializers.ModelSerializer):
    """For creating/updating reviews."""
    class Meta:
        model = BookReview
        fields = ('book', 'caption', 'rating', 'image', 'video')

    def validate(self, attrs):
        # Must have borrowed the book to review
        user = self.context['request'].user
        book = attrs['book']
        if user.role == 'Anggota':
            has_borrowed = user.transactions.filter(
                book=book, status__in=['returned', 'borrowed']
            ).exists()
            if not has_borrowed:
                raise serializers.ValidationError(
                    'You can only review books you have borrowed.'
                )
        return attrs

    def validate_image(self, value):
        if value and value.size > 5 * 1024 * 1024:  # 5MB
            raise serializers.ValidationError('Image file too large. Maximum 5MB.')
        return value

    def validate_video(self, value):
        if value and value.size > 50 * 1024 * 1024:  # 50MB
            raise serializers.ValidationError('Video file too large. Maximum 50MB.')
        return value


class UserFollowSerializer(serializers.ModelSerializer):
    follower = UserMiniSerializer(read_only=True)
    following = UserMiniSerializer(read_only=True)

    class Meta:
        model = UserFollow
        fields = ('id', 'follower', 'following', 'created_at')
        read_only_fields = ('id', 'created_at')


class UserProfileSerializer(serializers.ModelSerializer):
    """Extended user profile for social features."""
    full_name = serializers.SerializerMethodField()
    followers_count = serializers.SerializerMethodField()
    following_count = serializers.SerializerMethodField()
    reviews_count = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id', 'username', 'first_name', 'last_name', 'full_name', 'photo',
            'role', 'followers_count', 'following_count', 'reviews_count', 'is_following'
        )

    def get_full_name(self, obj):
        return obj.get_full_name()

    def get_followers_count(self, obj):
        return obj.followers.count()

    def get_following_count(self, obj):
        return obj.following.count()

    def get_reviews_count(self, obj):
        return obj.feed_reviews.count()

    def get_is_following(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated and request.user != obj:
            return UserFollow.objects.filter(follower=request.user, following=obj).exists()
        return False


class NotificationSerializer(serializers.ModelSerializer):
    sender = UserMiniSerializer(read_only=True)
    review = BookReviewListSerializer(read_only=True)
    comment = ReviewCommentSerializer(read_only=True)

    class Meta:
        model = Notification
        fields = (
            'id', 'sender', 'notification_type', 'review', 'comment',
            'is_read', 'created_at'
        )
        read_only_fields = ('id', 'created_at')
