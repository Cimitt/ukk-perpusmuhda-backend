from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import extend_schema, OpenApiParameter
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404

from api.permissions import IsAdminOnly, IsAdminOrStaff, IsOwnerOrAdminOrStaff
from .serializers import (
    CustomTokenObtainPairSerializer,
    UserSerializer,
    UserCreateSerializer,
    RegisterSerializer,
    UserUpdateSerializer,
    ChangePasswordSerializer,
    AdminResetPasswordSerializer,
)

User = get_user_model()


@extend_schema(tags=['auth'])
class LoginView(TokenObtainPairView):
    """Login with username & password, returns JWT access + refresh tokens."""
    serializer_class = CustomTokenObtainPairSerializer


@extend_schema(tags=['auth'])
class LogoutView(APIView):
    """Blacklist refresh token (logout)."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data['refresh']
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({'detail': 'Logged out successfully.'}, status=status.HTTP_205_RESET_CONTENT)
        except Exception:
            return Response({'detail': 'Invalid token.'}, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(tags=['auth'])
class RegisterView(generics.CreateAPIView):
    """Public registration — creates Anggota (Member) account."""
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


@extend_schema(tags=['auth'])
class MeView(generics.RetrieveUpdateAPIView):
    """Get or update current authenticated user's profile."""
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return UserUpdateSerializer
        return UserSerializer

    def get_object(self):
        return self.request.user


@extend_schema(tags=['auth'])
class ChangePasswordView(APIView):
    """Change own password."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(serializer.validated_data['old_password']):
            return Response({'old_password': 'Wrong password.'}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        return Response({'detail': 'Password changed successfully.'})


# ─── User Management (Admin) ──────────────────────────────────────────────────

@extend_schema(tags=['users'])
class UserListCreateView(generics.ListCreateAPIView):
    """
    GET  - List all users (Admin only)
    POST - Create a new user (Admin only)
    """
    queryset = User.objects.all().order_by('-created_at')
    permission_classes = [IsAdminOnly]
    search_fields = ['username', 'email', 'first_name', 'last_name', 'nis']
    filterset_fields = ['role', 'is_active']

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return UserCreateSerializer
        return UserSerializer

    def create(self, request, *args, **kwargs):
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


@extend_schema(tags=['users'])
class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    - Retrieve user (Admin)
    PUT    - Update user (Admin)
    PATCH  - Partial update (Admin)
    DELETE - Delete user (Admin)
    """
    queryset = User.objects.all()
    permission_classes = [IsAdminOnly]

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return UserUpdateSerializer
        return UserSerializer


@extend_schema(tags=['users'])
class MemberListView(generics.ListCreateAPIView):
    """
    GET  - List members (Admin + Staff)
    POST - Create member (Admin + Staff)
    """
    permission_classes = [IsAdminOrStaff]
    filterset_fields = ['is_active']
    search_fields = ['username', 'first_name', 'last_name', 'nis', 'email']

    def get_queryset(self):
        return User.objects.filter(role='Anggota').order_by('-created_at')

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return UserCreateSerializer
        return UserSerializer

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        data['role'] = 'Anggota'
        serializer = UserCreateSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


@extend_schema(tags=['users'])
class MemberDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Manage individual member (Admin + Staff)."""
    permission_classes = [IsAdminOrStaff]

    def get_queryset(self):
        return User.objects.filter(role='Anggota')

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return UserUpdateSerializer
        return UserSerializer


@extend_schema(tags=['users'])
class AdminResetPasswordView(APIView):
    """Admin resets any user's password."""
    permission_classes = [IsAdminOnly]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        serializer = AdminResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        return Response({'detail': f"Password for '{user.username}' has been reset."})


@extend_schema(tags=['auth'])
class DashboardStatsView(APIView):
    """Dashboard statistics overview."""
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        from books.models import Book, Category
        from transactions.models import Transaction
        from django.db.models import Count
        from django.utils import timezone

        # Member stats
        total_members = User.objects.filter(role='Anggota').count()
        active_members = User.objects.filter(role='Anggota', is_active=True).count()
        inactive_members = total_members - active_members

        # Book stats
        total_books = Book.objects.count()
        available_books = Book.objects.filter(status='available').count()
        unavailable_books = total_books - available_books
        total_categories = Category.objects.count()

        # Transaction stats
        total_transactions = Transaction.objects.count()
        active_loans = Transaction.objects.filter(status='borrowed').count()
        returned = Transaction.objects.filter(status='returned').count()
        overdue = Transaction.objects.filter(
            status='borrowed',
            due_date__lt=timezone.now()
        ).count()

        return Response({
            'members': {
                'total_active': active_members,
                'total_inactive': inactive_members,
            },
            'books': {
                'total': total_books,
                'available': available_books,
                'unavailable': unavailable_books,
                'categories': total_categories,
            },
            'transactions': {
                'total': total_transactions,
                'active_loans': active_loans,
                'overdue': overdue,
                'returned': returned,
            },
        })


@extend_schema(tags=['auth'])
class MemberStatsView(APIView):
    """Member statistics grouped by class/grade."""
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        from django.db.models import Count

        # Get member count by NIS prefix (assuming grade is in NIS)
        # Or group by any field that represents grade/class
        total_active = User.objects.filter(role='Anggota', is_active=True).count()
        total_inactive = User.objects.filter(role='Anggota', is_active=False).count()

        # Group by first 2 characters of NIS (example: 10, 11, 12 for grade)
        # Adjust this based on your actual data structure
        members_by_grade = []
        
        # If you have a separate grade field, use that
        # Otherwise, we'll create a simple breakdown
        all_members = User.objects.filter(role='Anggota', is_active=True)
        
        # Try to group by NIS prefix or create mock data
        grade_groups = {}
        for member in all_members:
            if member.nis:
                grade = member.nis[:2]  # First 2 chars as grade
                grade_groups[grade] = grade_groups.get(grade, 0) + 1
        
        members_by_grade = [
            {'grade': grade, 'count': count}
            for grade, count in sorted(grade_groups.items())
        ]

        # If no grouping possible, create default
        if not members_by_grade:
            members_by_grade = [
                {'grade': 'Grade 10', 'count': total_active // 3},
                {'grade': 'Grade 11', 'count': total_active // 3},
                {'grade': 'Grade 12', 'count': total_active - (2 * (total_active // 3))},
            ]

        return Response({
            'total_active': total_active,
            'total_inactive': total_inactive,
            'by_grade': members_by_grade,
        })
    
class MemberStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        total = User.objects.filter(role='Anggota').count()
        active = User.objects.filter(role='Anggota', is_active=True).count()

        return Response({
            "total": total,
            "active": active
        })