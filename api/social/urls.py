from django.urls import path
from .views import (
    FeedView,
    ExploreView,
    ReviewListCreateView,
    ReviewDetailView,
    UserReviewsView,
    LikeToggleView,
    CommentListCreateView,
    CommentDetailView,
    CommentRepliesView,
    FollowToggleView,
    FollowersListView,
    FollowingListView,
    UserProfileView,
    NotificationListView,
    NotificationMarkReadView,
)

urlpatterns = [
    # Feed
    path('feed/', FeedView.as_view(), name='feed'),
    path('explore/', ExploreView.as_view(), name='explore'),
    path('reviews/', ReviewListCreateView.as_view(), name='review-list'),
    path('reviews/<int:pk>/', ReviewDetailView.as_view(), name='review-detail'),
    path('users/<int:user_id>/reviews/', UserReviewsView.as_view(), name='user-reviews'),
    # Likes
    path('reviews/<int:review_id>/like/', LikeToggleView.as_view(), name='review-like'),
    # Comments
    path('reviews/<int:review_id>/comments/', CommentListCreateView.as_view(), name='comment-list'),
    path('comments/<int:pk>/', CommentDetailView.as_view(), name='comment-detail'),
    path('comments/<int:comment_id>/replies/', CommentRepliesView.as_view(), name='comment-replies'),
    # Follow
    path('users/<int:user_id>/follow/', FollowToggleView.as_view(), name='user-follow'),
    path('users/<int:user_id>/followers/', FollowersListView.as_view(), name='user-followers'),
    path('users/<int:user_id>/following/', FollowingListView.as_view(), name='user-following'),
    path('users/<int:pk>/profile/', UserProfileView.as_view(), name='user-profile'),
    # Notifications
    path('notifications/', NotificationListView.as_view(), name='notification-list'),
    path('notifications/mark-read/', NotificationMarkReadView.as_view(), name='notification-mark-all-read'),
    path('notifications/<int:pk>/mark-read/', NotificationMarkReadView.as_view(), name='notification-mark-read'),
]
