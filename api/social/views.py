from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema
from django.shortcuts import get_object_or_404
from django.db.models import Q

from social.models import BookReview, ReviewLike, ReviewComment, UserFollow, Notification
from accounts.models import User
from api.permissions import IsOwnerOrAdmin
from .serializers import (
    BookReviewListSerializer,
    BookReviewDetailSerializer,
    BookReviewWriteSerializer,
    ReviewCommentSerializer,
    UserFollowSerializer,
    UserProfileSerializer,
    NotificationSerializer,
)


# ─── Feed / Reviews ───────────────────────────────────────────────────────────

@extend_schema(tags=['feed'])
class FeedView(generics.ListAPIView):
    """
    Main feed - shows reviews from followed users + own reviews.
    Like Instagram home feed.
    """
    serializer_class = BookReviewListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        # Get reviews from people I follow + my own reviews
        following_ids = user.following.values_list('following_id', flat=True)
        return BookReview.objects.filter(
            Q(user__in=following_ids) | Q(user=user)
        ).select_related('user', 'book').order_by('-created_at')


@extend_schema(tags=['feed'])
class ExploreView(generics.ListAPIView):
    """
    Explore feed - all public reviews ordered by recent/popular.
    Like Instagram explore page.
    """
    serializer_class = BookReviewListSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['rating', 'book']
    search_fields = ['caption', 'book__title', 'user__username']
    ordering_fields = ['created_at', 'likes_count', 'comments_count']

    def get_queryset(self):
        return BookReview.objects.select_related('user', 'book').all()


@extend_schema(tags=['feed'])
class ReviewListCreateView(generics.ListCreateAPIView):
    """
    GET  - List all reviews (or filter by user/book)
    POST - Create new review
    """
    permission_classes = [IsAuthenticated]
    filterset_fields = ['user', 'book', 'rating']
    search_fields = ['caption', 'book__title']

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return BookReviewWriteSerializer
        return BookReviewListSerializer

    def get_queryset(self):
        return BookReview.objects.select_related('user', 'book').all()

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


@extend_schema(tags=['feed'])
class ReviewDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    - Review detail with comments
    PUT    - Update own review
    DELETE - Delete own review
    """
    queryset = BookReview.objects.select_related('user', 'book').prefetch_related('comments__user')
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return BookReviewWriteSerializer
        return BookReviewDetailSerializer


@extend_schema(tags=['feed'])
class UserReviewsView(generics.ListAPIView):
    """List all reviews by a specific user (profile view)."""
    serializer_class = BookReviewListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user_id = self.kwargs['user_id']
        return BookReview.objects.filter(user_id=user_id).select_related('user', 'book')


# ─── Likes ────────────────────────────────────────────────────────────────────

@extend_schema(tags=['likes'])
class LikeToggleView(APIView):
    """
    POST   - Like a review
    DELETE - Unlike a review
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, review_id):
        review = get_object_or_404(BookReview, pk=review_id)
        like, created = ReviewLike.objects.get_or_create(user=request.user, review=review)
        if not created:
            return Response({'detail': 'Already liked.'}, status=status.HTTP_200_OK)
        return Response({'detail': 'Liked.'}, status=status.HTTP_201_CREATED)

    def delete(self, request, review_id):
        review = get_object_or_404(BookReview, pk=review_id)
        deleted, _ = ReviewLike.objects.filter(user=request.user, review=review).delete()
        if not deleted:
            return Response({'detail': 'Not liked.'}, status=status.HTTP_404_NOT_FOUND)
        return Response({'detail': 'Unliked.'}, status=status.HTTP_204_NO_CONTENT)


# ─── Comments ─────────────────────────────────────────────────────────────────

@extend_schema(tags=['comments'])
class CommentListCreateView(generics.ListCreateAPIView):
    """
    GET  - List comments on a review
    POST - Add comment to a review
    """
    serializer_class = ReviewCommentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        review_id = self.kwargs['review_id']
        # Only root comments (replies fetched via serializer)
        return ReviewComment.objects.filter(
            review_id=review_id, parent__isnull=True
        ).select_related('user')

    def perform_create(self, serializer):
        review = get_object_or_404(BookReview, pk=self.kwargs['review_id'])
        serializer.save(user=self.request.user, review=review)


@extend_schema(tags=['comments'])
class CommentDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    - Comment detail with replies
    PUT    - Update own comment
    DELETE - Delete own comment
    """
    serializer_class = ReviewCommentSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]
    queryset = ReviewComment.objects.all()


@extend_schema(tags=['comments'])
class CommentRepliesView(generics.ListCreateAPIView):
    """
    GET  - Get replies to a comment
    POST - Reply to a comment
    """
    serializer_class = ReviewCommentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        parent_id = self.kwargs['comment_id']
        return ReviewComment.objects.filter(parent_id=parent_id).select_related('user')

    def perform_create(self, serializer):
        parent = get_object_or_404(ReviewComment, pk=self.kwargs['comment_id'])
        serializer.save(user=self.request.user, review=parent.review, parent=parent)


# ─── Follow ───────────────────────────────────────────────────────────────────

@extend_schema(tags=['follow'])
class FollowToggleView(APIView):
    """
    POST   - Follow a user
    DELETE - Unfollow a user
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, user_id):
        user_to_follow = get_object_or_404(User, pk=user_id)
        if user_to_follow == request.user:
            return Response({'detail': 'Cannot follow yourself.'}, status=status.HTTP_400_BAD_REQUEST)
        
        follow, created = UserFollow.objects.get_or_create(
            follower=request.user, following=user_to_follow
        )
        if not created:
            return Response({'detail': 'Already following.'}, status=status.HTTP_200_OK)
        return Response({'detail': 'Followed.'}, status=status.HTTP_201_CREATED)

    def delete(self, request, user_id):
        user_to_unfollow = get_object_or_404(User, pk=user_id)
        deleted, _ = UserFollow.objects.filter(
            follower=request.user, following=user_to_unfollow
        ).delete()
        if not deleted:
            return Response({'detail': 'Not following.'}, status=status.HTTP_404_NOT_FOUND)
        return Response({'detail': 'Unfollowed.'}, status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=['follow'])
class FollowersListView(generics.ListAPIView):
    """List user's followers."""
    serializer_class = UserFollowSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user_id = self.kwargs['user_id']
        return UserFollow.objects.filter(following_id=user_id).select_related('follower')


@extend_schema(tags=['follow'])
class FollowingListView(generics.ListAPIView):
    """List users that this user follows."""
    serializer_class = UserFollowSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user_id = self.kwargs['user_id']
        return UserFollow.objects.filter(follower_id=user_id).select_related('following')


# ─── User Profile ─────────────────────────────────────────────────────────────

@extend_schema(tags=['follow'])
class UserProfileView(generics.RetrieveAPIView):
    """User profile with social stats."""
    queryset = User.objects.all()
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]


# ─── Notifications ────────────────────────────────────────────────────────────

@extend_schema(tags=['feed'])
class NotificationListView(generics.ListAPIView):
    """List my notifications."""
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(
            recipient=self.request.user
        ).select_related('sender', 'review', 'comment')


@extend_schema(tags=['feed'])
class NotificationMarkReadView(APIView):
    """Mark notification(s) as read."""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk=None):
        if pk:
            # Mark single notification
            notif = get_object_or_404(Notification, pk=pk, recipient=request.user)
            notif.is_read = True
            notif.save()
            return Response({'detail': 'Marked as read.'})
        else:
            # Mark all as read
            count = Notification.objects.filter(
                recipient=request.user, is_read=False
            ).update(is_read=True)
            return Response({'detail': f'{count} notification(s) marked as read.'})
