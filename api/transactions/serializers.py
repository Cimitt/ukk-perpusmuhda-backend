from rest_framework import serializers
from django.utils import timezone
from django.conf import settings
from transactions.models import Transaction, Fine
from api.books.serializers import BookListSerializer
from api.accounts.serializers import UserSerializer


class FineSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fine
        fields = ('id', 'amount', 'status', 'paid_at', 'notes', 'created_at')
        read_only_fields = ('id', 'created_at')


class TransactionListSerializer(serializers.ModelSerializer):
    member_name = serializers.SerializerMethodField()
    book_title = serializers.CharField(source='book.title', read_only=True)
    book_barcode = serializers.CharField(source='book.barcode_number', read_only=True)
    processed_by_name = serializers.SerializerMethodField()
    is_overdue = serializers.BooleanField(read_only=True)
    fine_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Transaction
        fields = (
            'id', 'member', 'member_name', 'book', 'book_title', 'book_barcode',
            'processed_by', 'processed_by_name', 'borrow_date', 'due_date',
            'return_date', 'status', 'is_overdue', 'fine_amount', 'created_at'
        )

    def get_member_name(self, obj):
        return obj.member.get_full_name() or obj.member.username

    def get_processed_by_name(self, obj):
        if obj.processed_by:
            return obj.processed_by.get_full_name() or obj.processed_by.username
        return None


class TransactionDetailSerializer(serializers.ModelSerializer):
    member = UserSerializer(read_only=True)
    book = BookListSerializer(read_only=True)
    processed_by = UserSerializer(read_only=True)
    fine = FineSerializer(read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)
    fine_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    overdue_days = serializers.IntegerField(read_only=True)

    class Meta:
        model = Transaction
        fields = (
            'id', 'member', 'book', 'processed_by', 'borrow_date', 'due_date',
            'return_date', 'status', 'notes', 'is_overdue', 'overdue_days',
            'fine_amount', 'fine', 'created_at', 'updated_at'
        )


class BorrowSerializer(serializers.Serializer):
    """Used by staff to initiate a borrowing."""
    member_id = serializers.IntegerField(help_text='Member user ID')
    barcode = serializers.CharField(help_text='Book barcode number or ISBN')
    due_date = serializers.DateTimeField(required=False, help_text='Custom due date (optional)')
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate_barcode(self, value):
        from books.models import Book
        from django.db.models import Q
        book = Book.objects.filter(Q(barcode_number__iexact=value) | Q(isbn__iexact=value)).first()
        if not book:
            raise serializers.ValidationError(f"No book found with barcode '{value}'.")
        if book.available_stock <= 0:
            raise serializers.ValidationError(f"Book '{book.title}' is not available.")
        self._book = book
        return value

    def validate_member_id(self, value):
        from accounts.models import User
        try:
            user = User.objects.get(pk=value, role='Anggota', is_active=True)
            self._member = user
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError('Active member not found.')

    def get_book(self):
        return getattr(self, '_book', None)

    def get_member(self):
        return getattr(self, '_member', None)


class ReturnSerializer(serializers.Serializer):
    """Used by staff to process a book return."""
    barcode = serializers.CharField(help_text='Book barcode or ISBN')
    member_id = serializers.IntegerField(required=False, help_text='Optional: specify member to disambiguate')
    notes = serializers.CharField(required=False, allow_blank=True)


class FinePaySerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, allow_blank=True)
