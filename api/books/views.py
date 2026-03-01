from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter
from django.shortcuts import get_object_or_404
from django.db.models import Q

from books.models import Category, Book, FavoriteBook, BookReview
from api.permissions import IsAdminOrStaff, IsAdminOrStaffOrReadOnly, IsOwnerOrAdmin
from .serializers import (
    CategorySerializer,
    BookListSerializer,
    BookDetailSerializer,
    BookWriteSerializer,
    FavoriteBookSerializer,
    BookReviewSerializer,
    BarcodeSearchSerializer,
)


# ─── Categories ───────────────────────────────────────────────────────────────

@extend_schema(tags=['categories'])
class CategoryListCreateView(generics.ListCreateAPIView):
    """
    GET  - List all categories (authenticated)
    POST - Create category (Admin + Staff)
    """
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrStaffOrReadOnly]
    search_fields = ['name']
    pagination_class = None


@extend_schema(tags=['categories'])
class CategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve / Update / Delete category (Admin + Staff)."""
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrStaffOrReadOnly]


# ─── Books ────────────────────────────────────────────────────────────────────

@extend_schema(tags=['books'])
class BookListCreateView(generics.ListCreateAPIView):
    """
    GET  - List books with filters (authenticated)
    POST - Create book (Admin + Staff)
    """
    permission_classes = [IsAdminOrStaffOrReadOnly]
    filterset_fields = ['status', 'category', 'year_published']
    search_fields = ['title', 'author', 'isbn', 'barcode_number', 'publisher']
    ordering_fields = ['title', 'author', 'created_at', 'year_published']

    def get_queryset(self):
        return Book.objects.select_related('category').all()

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return BookWriteSerializer
        return BookListSerializer

    def create(self, request, *args, **kwargs):
        serializer = BookWriteSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        book = serializer.save()
        return Response(BookDetailSerializer(book, context={'request': request}).data, status=status.HTTP_201_CREATED)


@extend_schema(tags=['books'])
class BookDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    - Book detail (authenticated)
    PUT    - Update book (Admin + Staff)
    DELETE - Delete book (Admin + Staff)
    """
    queryset = Book.objects.select_related('category').all()
    permission_classes = [IsAdminOrStaffOrReadOnly]

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return BookWriteSerializer
        return BookDetailSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = BookWriteSerializer(instance, data=request.data, partial=partial, context={'request': request})
        serializer.is_valid(raise_exception=True)
        book = serializer.save()
        return Response(BookDetailSerializer(book, context={'request': request}).data)


@extend_schema(
    tags=['books'],
    parameters=[OpenApiParameter('barcode', str, description='Barcode number or manual entry')]
)
class BookBarcodeSearchView(APIView):
    """
    Lookup a book by barcode scan or manual barcode number entry.
    Supports ISBN fallback search.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        barcode = request.query_params.get('barcode', '').strip()
        if not barcode:
            return Response({'detail': 'barcode parameter is required.'}, status=status.HTTP_400_BAD_REQUEST)

        book = Book.objects.filter(
            Q(barcode_number__iexact=barcode) | Q(isbn__iexact=barcode)
        ).first()

        if not book:
            return Response({'detail': f"No book found with barcode '{barcode}'."}, status=status.HTTP_404_NOT_FOUND)

        return Response(BookDetailSerializer(book, context={'request': request}).data)

    def post(self, request):
        serializer = BarcodeSearchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        barcode = serializer.validated_data['barcode'].strip()

        book = Book.objects.filter(
            Q(barcode_number__iexact=barcode) | Q(isbn__iexact=barcode)
        ).first()

        if not book:
            return Response({'detail': f"No book found with barcode '{barcode}'."}, status=status.HTTP_404_NOT_FOUND)

        return Response(BookDetailSerializer(book, context={'request': request}).data)


# ─── Favorites ────────────────────────────────────────────────────────────────

@extend_schema(tags=['favorites'])
class FavoriteListView(generics.ListAPIView):
    """List current user's favorite books."""
    serializer_class = FavoriteBookSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return FavoriteBook.objects.filter(user=self.request.user).select_related('book', 'book__category')


@extend_schema(tags=['favorites'])
class FavoriteToggleView(APIView):
    """
    POST   - Add book to favorites
    DELETE - Remove book from favorites
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, book_id):
        book = get_object_or_404(Book, pk=book_id)
        favorite, created = FavoriteBook.objects.get_or_create(user=request.user, book=book)
        if not created:
            return Response({'detail': 'Book is already in your favorites.'}, status=status.HTTP_200_OK)
        return Response(FavoriteBookSerializer(favorite, context={'request': request}).data, status=status.HTTP_201_CREATED)

    def delete(self, request, book_id):
        book = get_object_or_404(Book, pk=book_id)
        deleted, _ = FavoriteBook.objects.filter(user=request.user, book=book).delete()
        if not deleted:
            return Response({'detail': 'Book not in favorites.'}, status=status.HTTP_404_NOT_FOUND)
        return Response({'detail': 'Removed from favorites.'}, status=status.HTTP_204_NO_CONTENT)


# ─── Reviews ──────────────────────────────────────────────────────────────────

@extend_schema(tags=['reviews'])
class BookReviewListCreateView(generics.ListCreateAPIView):
    """
    GET  - List reviews for a book (authenticated)
    POST - Post a review (Member only — must have borrowed the book)
    """
    serializer_class = BookReviewSerializer
    permission_classes = [IsAuthenticated]
    ordering_fields = ['created_at', 'rating']

    def get_queryset(self):
        return BookReview.objects.filter(book_id=self.kwargs['book_id']).select_related('user')

    def perform_create(self, serializer):
        book = get_object_or_404(Book, pk=self.kwargs['book_id'])
        # Check if user has borrowed this book
        user = self.request.user
        if user.role == 'Anggota':
            has_borrowed = user.transactions.filter(book=book, status__in=['returned', 'borrowed']).exists()
            if not has_borrowed:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied('You can only review books you have borrowed.')
        serializer.save(user=user, book=book)


@extend_schema(tags=['reviews'])
class BookReviewDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    - Review detail
    PUT    - Update own review (owner or Admin/Staff)
    DELETE - Delete own review (owner or Admin/Staff)
    """
    serializer_class = BookReviewSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]
    queryset = BookReview.objects.all()

    def perform_update(self, serializer):
        serializer.save(user=self.request.user)


@extend_schema(tags=['books'])
class BookStatsView(APIView):
    """Book inventory statistics."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from django.db.models import Count

        total = Book.objects.count()
        available = Book.objects.filter(status='available').count()
        unavailable = total - available

        # Books by category
        by_category = list(
            Category.objects.annotate(count=Count('books'))
                   .values('name', 'count')
                   .order_by('-count')
        )

        return Response({
            'total': total,
            'available': available,
            'unavailable': unavailable,
            'by_category': by_category,
        })