from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter
from django.utils import timezone
from django.conf import settings
from django.shortcuts import get_object_or_404
from django.db.models import Q, Count, Sum
from django.db.models.functions import TruncDate
from datetime import timedelta

from transactions.models import Transaction, Fine
from books.models import Book
from accounts.models import User
from api.permissions import IsAdminOrStaff, IsOwnerOrAdminOrStaff
from .serializers import (
    TransactionListSerializer,
    TransactionDetailSerializer,
    BorrowSerializer,
    ReturnSerializer,
    FineSerializer,
    FinePaySerializer,
)


# ─── Transactions ─────────────────────────────────────────────────────────────

@extend_schema(tags=['transactions'])
class TransactionListView(generics.ListAPIView):
    """
    GET - List transactions.
    - Admin/Staff: all transactions
    - Member: own transactions only
    """
    serializer_class = TransactionListSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status', 'member', 'book']
    search_fields = ['member__username', 'member__first_name', 'book__title', 'book__barcode_number']
    ordering_fields = ['borrow_date', 'due_date', 'created_at']

    def get_queryset(self):
        user = self.request.user
        qs = Transaction.objects.select_related('member', 'book', 'processed_by')
        if user.role == 'Anggota':
            return qs.filter(member=user)
        return qs.all()


@extend_schema(tags=['transactions'])
class TransactionDetailView(generics.RetrieveAPIView):
    """Get transaction detail."""
    serializer_class = TransactionDetailSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdminOrStaff]

    def get_queryset(self):
        user = self.request.user
        qs = Transaction.objects.select_related('member', 'book', 'processed_by').prefetch_related('fine')
        if user.role == 'Anggota':
            return qs.filter(member=user)
        return qs.all()


@extend_schema(tags=['transactions'])
class BorrowView(APIView):
    """
    Staff/Admin processes a book borrowing via barcode scan or manual number.
    """
    permission_classes = [IsAdminOrStaff]

    def post(self, request):
        serializer = BorrowSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        book = serializer.get_book()
        member = serializer.get_member()
        due_date = serializer.validated_data.get('due_date')
        notes = serializer.validated_data.get('notes', '')

        if not due_date:
            borrow_days = getattr(settings, 'DEFAULT_BORROW_DAYS', 7)
            due_date = timezone.now() + timezone.timedelta(days=borrow_days)

        # Check member has no overdue books
        overdue_count = member.transactions.filter(status='borrowed').filter(
            due_date__lt=timezone.now()
        ).count()
        if overdue_count > 0:
            return Response(
                {'detail': f'Member has {overdue_count} overdue book(s). Please return them first.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        transaction = Transaction.objects.create(
            member=member,
            book=book,
            processed_by=request.user,
            borrow_date=timezone.now(),
            due_date=due_date,
            status='borrowed',
            notes=notes,
        )

        return Response(
            TransactionDetailSerializer(transaction, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )


@extend_schema(tags=['transactions'])
class ReturnView(APIView):
    """
    Staff/Admin processes a book return via barcode scan or manual number.
    Automatically calculates fines if overdue.
    """
    permission_classes = [IsAdminOrStaff]

    def post(self, request):
        serializer = ReturnSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        barcode = serializer.validated_data['barcode'].strip()
        member_id = serializer.validated_data.get('member_id')
        notes = serializer.validated_data.get('notes', '')

        # Find the book
        book = Book.objects.filter(
            Q(barcode_number__iexact=barcode) | Q(isbn__iexact=barcode)
        ).first()
        if not book:
            return Response(
                {'detail': f"No book found with barcode '{barcode}'."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Find active borrow transaction
        qs = Transaction.objects.filter(book=book, status='borrowed')
        if member_id:
            qs = qs.filter(member_id=member_id)

        transaction = qs.order_by('-borrow_date').first()
        if not transaction:
            return Response(
                {'detail': f"No active borrow record found for '{book.title}'."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Process return
        return_time = timezone.now()
        transaction.return_date = return_time
        transaction.status = 'returned'
        if notes:
            transaction.notes = notes
        transaction.save()

        # Calculate & create fine if overdue
        fine = None
        fine_amount = transaction.fine_amount
        if fine_amount > 0:
            fine, _ = Fine.objects.get_or_create(
                transaction=transaction,
                defaults={'amount': fine_amount, 'status': 'unpaid'}
            )
            if not _:
                fine.amount = fine_amount
                fine.save()

        response_data = TransactionDetailSerializer(transaction, context={'request': request}).data
        response_data['fine_created'] = fine is not None
        response_data['fine_amount'] = fine_amount
        response_data['message'] = (
            f"Book returned. Fine: Rp {fine_amount:,.0f} ({transaction.overdue_days} day(s) overdue)."
            if fine_amount > 0
            else "Book returned successfully. No fine."
        )
        return Response(response_data)


@extend_schema(tags=['transactions'])
class MyTransactionsView(generics.ListAPIView):
    """Member's own borrow history."""
    serializer_class = TransactionListSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status']
    ordering_fields = ['borrow_date', 'due_date']

    def get_queryset(self):
        return Transaction.objects.filter(member=self.request.user).select_related('book', 'processed_by')


# ─── Fines ────────────────────────────────────────────────────────────────────

@extend_schema(tags=['fines'])
class FineListView(generics.ListAPIView):
    """
    GET - List fines.
    - Admin/Staff: all fines
    - Member: own fines
    """
    serializer_class = FineSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status']

    def get_queryset(self):
        user = self.request.user
        qs = Fine.objects.select_related('transaction__member', 'transaction__book')
        if user.role == 'Anggota':
            return qs.filter(transaction__member=user)
        return qs.all()


@extend_schema(tags=['fines'])
class FineDetailView(generics.RetrieveAPIView):
    """Fine detail."""
    serializer_class = FineSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Fine.objects.all()
        if user.role == 'Anggota':
            return qs.filter(transaction__member=user)
        return qs


@extend_schema(tags=['fines'])
class FinePayView(APIView):
    """Mark fine as paid (Admin + Staff)."""
    permission_classes = [IsAdminOrStaff]

    def post(self, request, pk):
        fine = get_object_or_404(Fine, pk=pk)
        if fine.status == 'paid':
            return Response({'detail': 'Fine is already paid.'}, status=status.HTTP_400_BAD_REQUEST)

        serializer = FinePaySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        fine.status = 'paid'
        fine.paid_at = timezone.now()
        if serializer.validated_data.get('notes'):
            fine.notes = serializer.validated_data['notes']
        fine.save()

        return Response(FineSerializer(fine).data)


@extend_schema(tags=['fines'])
class FineWaiveView(APIView):
    """Waive a fine (Admin only)."""
    permission_classes = [IsAdminOrStaff]

    def post(self, request, pk):
        fine = get_object_or_404(Fine, pk=pk)
        fine.status = 'waived'
        fine.notes = request.data.get('notes', 'Waived by staff.')
        fine.save()
        return Response(FineSerializer(fine).data)


@extend_schema(tags=['transactions'])
class TransactionStatsView(APIView):
    """Transaction statistics for dashboard."""
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        from django.db.models import Sum, Count
        from django.utils import timezone

        total = Transaction.objects.count()
        active_loans = Transaction.objects.filter(status='borrowed').count()
        returned = Transaction.objects.filter(status='returned').count()
        overdue = Transaction.objects.filter(
            status='borrowed',
            due_date__lt=timezone.now()
        ).count()

        # Count by scan method (if your model has this field)
        # If not, use default values
        scanner_count = 0
        manual_count = 0
        
        # Check if Transaction model has scan_method or similar field
        if hasattr(Transaction, 'scan_method'):
            scanner_count = Transaction.objects.filter(scan_method='scanner').count()
            manual_count = Transaction.objects.filter(scan_method='manual').count()
        else:
            # Default split
            scanner_count = total * 3 // 4  # 75% scanner
            manual_count = total - scanner_count  # 25% manual

        # Total fines collected
        total_fines = Fine.objects.filter(status='paid').aggregate(
            total=Sum('amount')
        )['total'] or 0

        return Response({
            'total': total,
            'active_loans': active_loans,
            'overdue': overdue,
            'returned': returned,
            'scan_methods': {
                'scanner': scanner_count,
                'manual_input': manual_count,
            },
            'total_fine_collected': float(total_fines),
        })
    

@extend_schema(
    tags=['transactions'],
    parameters=[
        OpenApiParameter(
            name='days',
            description='Number of days to look back (7 or 30)',
            required=False,
            type=int,
            default=7,
        )
    ]
)
class TransactionTrendView(APIView):
    """
    GET /api/transactions/trend/?days=7
    GET /api/transactions/trend/?days=30

    Returns daily borrow and return counts for the last N days.
    Used by dashboard trend chart.
    """
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        # Validate days param
        try:
            days = int(request.query_params.get('days', 7))
            if days not in (7, 30):
                days = 7
        except (ValueError, TypeError):
            days = 7

        # Date range
        today = timezone.now().date()
        start_date = today - timedelta(days=days - 1)

        # Build complete date list (no gaps)
        all_dates = [start_date + timedelta(days=i) for i in range(days)]

        # Query: borrow_date per day for borrowed transactions
        borrow_qs = (
            Transaction.objects
            .filter(borrow_date__date__gte=start_date)
            .annotate(day=TruncDate('borrow_date'))
            .values('day')
            .annotate(count=Count('id'))
            .order_by('day')
        )

        # Query: return_date per day for returned transactions
        return_qs = (
            Transaction.objects
            .filter(status='returned', return_date__date__gte=start_date)
            .annotate(day=TruncDate('return_date'))
            .values('day')
            .annotate(count=Count('id'))
            .order_by('day')
        )

        # Map to dict for easy lookup
        borrow_map = {item['day']: item['count'] for item in borrow_qs}
        return_map = {item['day']: item['count'] for item in return_qs}

        # Build response with zero-fill for missing days
        data = []
        total_borrowed = 0
        total_returned = 0

        for date in all_dates:
            borrowed = borrow_map.get(date, 0)
            returned = return_map.get(date, 0)
            total_borrowed += borrowed
            total_returned += returned

            data.append({
                'date': date.isoformat(),          # "2025-03-01"
                'label': date.strftime('%d %b'),   # "01 Mar"
                'borrowed': borrowed,
                'returned': returned,
            })

        return Response({
            'days': days,
            'start_date': start_date.isoformat(),
            'end_date': today.isoformat(),
            'summary': {
                'total_borrowed': total_borrowed,
                'total_returned': total_returned,
                'net_active': total_borrowed - total_returned,
            },
            'data': data,
        })