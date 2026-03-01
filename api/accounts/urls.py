from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    LoginView,
    LogoutView,
    RegisterView,
    MeView,
    ChangePasswordView,
    UserListCreateView,
    UserDetailView,
    MemberListView,
    MemberDetailView,
    AdminResetPasswordView,
    DashboardStatsView,
    MemberStatsView,
)

urlpatterns = [
    # Auth
    path('login/', LoginView.as_view(), name='auth-login'),
    path('logout/', LogoutView.as_view(), name='auth-logout'),
    path('register/', RegisterView.as_view(), name='auth-register'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('me/', MeView.as_view(), name='auth-me'),
    path('me/change-password/', ChangePasswordView.as_view(), name='auth-change-password'),

    # Stats — HARUS di atas route dengan <pk> agar tidak tertangkap sebagai pk
    path('dashboard/', DashboardStatsView.as_view(), name='auth-dashboard'),
    path('members/stats/', MemberStatsView.as_view(), name='member-stats'),

    # User management (Admin)
    path('users/', UserListCreateView.as_view(), name='user-list'),
    path('users/<int:pk>/', UserDetailView.as_view(), name='user-detail'),
    path('users/<int:pk>/reset-password/', AdminResetPasswordView.as_view(), name='user-reset-password'),

    # Member management (Admin + Staff)
    path('members/', MemberListView.as_view(), name='member-list'),
    path('members/<int:pk>/', MemberDetailView.as_view(), name='member-detail'),
]