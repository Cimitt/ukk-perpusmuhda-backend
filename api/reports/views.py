from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter
from django.db.models import Count, Sum, Q
from django.utils import timezone
from django.http import HttpResponse
import datetime

from transactions.models import Transaction, Fine
from books.models import Book, Category
from accounts.models import User
from api.permissions import IsAdminOrStaff


@extend_schema(tags=['reports'])
class DashboardStatsView(APIView):
    """Summary statistics for dashboard (Admin + Staff)."""
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        now = timezone.now()
        return Response({
            'total_books': Book.objects.count(),
            'available_books': Book.objects.filter(status='available').count(),
            'total_members': User.objects.filter(role='Anggota').count(),
            'active_members': User.objects.filter(role='Anggota', is_active=True).count(),
            'total_categories': Category.objects.count(),
            'active_borrows': Transaction.objects.filter(status='borrowed').count(),
            'overdue_borrows': Transaction.objects.filter(
                status='borrowed', due_date__lt=now
            ).count(),
            'total_returned': Transaction.objects.filter(status='returned').count(),
            'unpaid_fines': Fine.objects.filter(status='unpaid').count(),
            'unpaid_fine_total': Fine.objects.filter(status='unpaid').aggregate(
                total=Sum('amount')
            )['total'] or 0,
        })


@extend_schema(tags=['reports'])
class ReportMembersView(APIView):
    """Member list report (Admin + Staff)."""
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        members = User.objects.filter(role='Anggota').annotate(
            total_borrows=Count('transactions'),
            active_borrows=Count('transactions', filter=Q(transactions__status='borrowed')),
        ).values(
            'id', 'username', 'first_name', 'last_name', 'email', 'nis',
            'is_active', 'total_borrows', 'active_borrows', 'created_at'
        )
        return Response(list(members))


@extend_schema(tags=['reports'])
class ReportBooksView(APIView):
    """Book list report with borrow stats (Admin + Staff)."""
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        books = Book.objects.select_related('category').annotate(
            total_borrowed=Count('transactions'),
            currently_borrowed=Count('transactions', filter=Q(transactions__status='borrowed')),
        ).values(
            'id', 'title', 'author', 'publisher', 'year_published',
            'category__name', 'stock', 'status', 'barcode_number',
            'total_borrowed', 'currently_borrowed'
        )
        return Response(list(books))


@extend_schema(tags=['reports'])
class ReportBorrowsView(APIView):
    """Borrow/return report with optional date filter (Admin + Staff)."""
    permission_classes = [IsAdminOrStaff]

    @extend_schema(parameters=[
        OpenApiParameter('start_date', str, description='YYYY-MM-DD'),
        OpenApiParameter('end_date', str, description='YYYY-MM-DD'),
        OpenApiParameter('status', str, description='borrowed | returned | overdue'),
    ])
    def get(self, request):
        qs = Transaction.objects.select_related('member', 'book', 'processed_by')

        start = request.query_params.get('start_date')
        end = request.query_params.get('end_date')
        status_filter = request.query_params.get('status')

        if start:
            qs = qs.filter(borrow_date__date__gte=start)
        if end:
            qs = qs.filter(borrow_date__date__lte=end)
        if status_filter:
            qs = qs.filter(status=status_filter)

        data = [
            {
                'id': t.id,
                'member': t.member.get_full_name() or t.member.username,
                'member_nis': t.member.nis,
                'book': t.book.title,
                'book_barcode': t.book.barcode_number,
                'borrow_date': t.borrow_date,
                'due_date': t.due_date,
                'return_date': t.return_date,
                'status': t.status,
                'is_overdue': t.is_overdue,
                'overdue_days': t.overdue_days,
                'fine_amount': t.fine_amount,
            }
            for t in qs.order_by('-borrow_date')
        ]
        return Response(data)


@extend_schema(tags=['reports'])
class ReportFinesView(APIView):
    """Fine report (Admin + Staff)."""
    permission_classes = [IsAdminOrStaff]

    @extend_schema(parameters=[
        OpenApiParameter('status', str, description='unpaid | paid | waived'),
    ])
    def get(self, request):
        qs = Fine.objects.select_related('transaction__member', 'transaction__book')
        status_filter = request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)

        data = [
            {
                'id': f.id,
                'member': f.transaction.member.get_full_name() or f.transaction.member.username,
                'member_nis': f.transaction.member.nis,
                'book': f.transaction.book.title,
                'borrow_date': f.transaction.borrow_date,
                'due_date': f.transaction.due_date,
                'return_date': f.transaction.return_date,
                'overdue_days': f.transaction.overdue_days,
                'amount': f.amount,
                'status': f.status,
                'paid_at': f.paid_at,
                'created_at': f.created_at,
            }
            for f in qs.order_by('-created_at')
        ]
        return Response({'results': data, 'total': len(data)})
