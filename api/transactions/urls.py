from django.urls import path
from .views import (
    TransactionListView,
    TransactionDetailView,
    BorrowView,
    ReturnView,
    MyTransactionsView,
    FineListView,
    FineDetailView,
    FinePayView,
    FineWaiveView,
    TransactionStatsView,
    TransactionTrendView,  
)

urlpatterns = [
    # Transactions
    path('', TransactionListView.as_view(), name='transaction-list'),
    path('stats/', TransactionStatsView.as_view(), name='transaction-stats'),
    path('trend/', TransactionTrendView.as_view(), name='transaction-trend'), 
    path('<int:pk>/', TransactionDetailView.as_view(), name='transaction-detail'),
    path('borrow/', BorrowView.as_view(), name='transaction-borrow'),
    path('return/', ReturnView.as_view(), name='transaction-return'),
    path('my/', MyTransactionsView.as_view(), name='my-transactions'),

    # Fines
    path('fines/', FineListView.as_view(), name='fine-list'),
    path('fines/<int:pk>/', FineDetailView.as_view(), name='fine-detail'),
    path('fines/<int:pk>/pay/', FinePayView.as_view(), name='fine-pay'),
    path('fines/<int:pk>/waive/', FineWaiveView.as_view(), name='fine-waive'),
]