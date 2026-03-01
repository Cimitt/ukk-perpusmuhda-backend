from django.urls import path
from .views import (
    DashboardStatsView,
    ReportMembersView,
    ReportBooksView,
    ReportBorrowsView,
    ReportFinesView,
)

urlpatterns = [
    path('dashboard/', DashboardStatsView.as_view(), name='report-dashboard'),
    path('members/', ReportMembersView.as_view(), name='report-members'),
    path('books/', ReportBooksView.as_view(), name='report-books'),
    path('borrows/', ReportBorrowsView.as_view(), name='report-borrows'),
    path('fines/', ReportFinesView.as_view(), name='report-fines'),
]
