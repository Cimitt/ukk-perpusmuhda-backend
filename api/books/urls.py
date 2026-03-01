from django.urls import path
from .views import (
    CategoryListCreateView,
    CategoryDetailView,
    BookListCreateView,
    BookDetailView,
    BookBarcodeSearchView,
    FavoriteListView,
    FavoriteToggleView,
    BookReviewListCreateView,
    BookReviewDetailView,
    BookStatsView,  # ← Tambahkan
)

urlpatterns = [
    # Categories
    path('categories/', CategoryListCreateView.as_view(), name='category-list'),
    path('categories/<int:pk>/', CategoryDetailView.as_view(), name='category-detail'),
    
    # Books
    path('', BookListCreateView.as_view(), name='book-list'),
    path('stats/', BookStatsView.as_view(), name='book-stats'),  # ← Tambahkan (harus sebelum <int:pk>)
    path('<int:pk>/', BookDetailView.as_view(), name='book-detail'),
    path('barcode/', BookBarcodeSearchView.as_view(), name='book-barcode'),
    
    # Favorites
    path('favorites/', FavoriteListView.as_view(), name='favorite-list'),
    path('<int:book_id>/favorite/', FavoriteToggleView.as_view(), name='favorite-toggle'),
    
    # Reviews
    path('<int:book_id>/reviews/', BookReviewListCreateView.as_view(), name='review-list'),
    path('reviews/<int:pk>/', BookReviewDetailView.as_view(), name='review-detail'),
]