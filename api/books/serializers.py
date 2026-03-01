from rest_framework import serializers
from books.models import Category, Book, FavoriteBook, BookReview


class CategorySerializer(serializers.ModelSerializer):
    book_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ('id', 'name', 'description', 'book_count', 'created_at')
        read_only_fields = ('id', 'created_at')

    def get_book_count(self, obj):
        return obj.books.count()


class BookListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views."""
    category_name = serializers.CharField(source='category.name', read_only=True)
    available_stock = serializers.IntegerField(read_only=True)
    average_rating = serializers.FloatField(read_only=True)
    is_favorited = serializers.SerializerMethodField()

    class Meta:
        model = Book
        fields = (
            'id', 'title', 'author', 'publisher', 'year_published',
            'category', 'category_name', 'cover_image', 'barcode_number',
            'stock', 'available_stock', 'status', 'average_rating', 'is_favorited'
        )

    def get_is_favorited(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.favorited_by.filter(user=request.user).exists()
        return False


class BookDetailSerializer(serializers.ModelSerializer):
    """Full detail serializer."""
    category_name = serializers.CharField(source='category.name', read_only=True)
    available_stock = serializers.IntegerField(read_only=True)
    average_rating = serializers.FloatField(read_only=True)
    review_count = serializers.SerializerMethodField()
    is_favorited = serializers.SerializerMethodField()

    class Meta:
        model = Book
        fields = (
            'id', 'title', 'author', 'publisher', 'year_published', 'isbn',
            'category', 'category_name', 'cover_image', 'barcode_number', 'barcode_image',
            'description', 'stock', 'available_stock', 'status',
            'average_rating', 'review_count', 'is_favorited', 'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'barcode_number', 'barcode_image', 'created_at', 'updated_at')

    def get_review_count(self, obj):
        return obj.reviews.count()

    def get_is_favorited(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.favorited_by.filter(user=request.user).exists()
        return False


class BookWriteSerializer(serializers.ModelSerializer):
    """For create/update — no read-only computed fields."""
    class Meta:
        model = Book
        fields = (
            'barcode_number', 'title', 'author', 'publisher', 'year_published', 'isbn',
            'category', 'cover_image', 'description', 'stock', 'status'
        )

    def validate_isbn(self, value):
        # Abaikan jika kosong
        if not value:
            return value
        # Cek unik
        qs = Book.objects.filter(isbn=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)  # jangan bandingkan dengan diri sendiri
        if qs.exists():
            raise serializers.ValidationError("ISBN ini sudah digunakan oleh buku lain.")
        return value


class FavoriteBookSerializer(serializers.ModelSerializer):
    book = BookListSerializer(read_only=True)
    book_id = serializers.PrimaryKeyRelatedField(
        queryset=Book.objects.all(), source='book', write_only=True
    )

    class Meta:
        model = FavoriteBook
        fields = ('id', 'book', 'book_id', 'created_at')
        read_only_fields = ('id', 'created_at')


class BookReviewSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = BookReview
        fields = ('id', 'user', 'username', 'full_name', 'book', 'review', 'rating', 'created_at', 'updated_at')
        read_only_fields = ('id', 'user', 'created_at', 'updated_at')

    def get_full_name(self, obj):
        return obj.user.get_full_name()

    def validate_rating(self, value):
        if not (1 <= value <= 5):
            raise serializers.ValidationError('Rating must be between 1 and 5.')
        return value


class BarcodeSearchSerializer(serializers.Serializer):
    """For barcode/manual number lookup."""
    barcode = serializers.CharField(help_text='Barcode number or manual entry')
