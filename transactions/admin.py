from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from .models import Transaction, Fine


class FineInline(admin.StackedInline):
    model = Fine
    extra = 0
    readonly_fields = ('created_at', 'updated_at')
    fields = ('amount', 'status', 'paid_at', 'notes')


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'member', 'book_title', 'processed_by',
        'borrow_date', 'due_date', 'return_date',
        'status_badge', 'fine_amount_display', 'created_at'
    )
    list_filter = ('status', 'borrow_date', 'due_date')
    search_fields = (
        'member__username', 'member__first_name', 'member__last_name',
        'book__title', 'book__barcode_number', 'book__isbn'
    )
    readonly_fields = ('created_at', 'updated_at', 'fine_amount_display')
    inlines = [FineInline]
    ordering = ('-created_at',)
    list_per_page = 25
    date_hierarchy = 'borrow_date'

    fieldsets = (
        ('Transaction', {
            'fields': ('member', 'book', 'processed_by')
        }),
        ('Dates', {
            'fields': ('borrow_date', 'due_date', 'return_date')
        }),
        ('Status & Notes', {
            'fields': ('status', 'notes', 'fine_amount_display')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def book_title(self, obj):
        return obj.book.title
    book_title.short_description = 'Book'

    def status_badge(self, obj):
        colors = {'borrowed': '#1976D2', 'returned': '#388E3C', 'overdue': '#D32F2F'}
        labels = {'borrowed': 'Borrowed', 'returned': 'Returned', 'overdue': 'Overdue'}
        # Auto-detect overdue
        if obj.status == 'borrowed' and obj.is_overdue:
            color, label = '#D32F2F', 'OVERDUE'
        else:
            color = colors.get(obj.status, '#757575')
            label = labels.get(obj.status, obj.status)
        return format_html(
            '<span style="color:{};font-weight:bold;padding:2px 8px;border-radius:10px;background:{}22;">{}</span>',
            color, color, label
        )
    status_badge.short_description = 'Status'

    def fine_amount_display(self, obj):
        amount = obj.fine_amount
        if amount > 0:
            return format_html('<b style="color:#D32F2F;">Rp {:,.0f}</b>', amount)
        return format_html('<span style="color:green;">No Fine</span>')
    fine_amount_display.short_description = 'Fine'


@admin.register(Fine)
class FineAdmin(admin.ModelAdmin):
    list_display = ('id', 'member_name', 'book_title', 'amount_display', 'status_badge', 'paid_at', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('transaction__member__username', 'transaction__book__title')
    readonly_fields = ('created_at', 'updated_at')

    def member_name(self, obj):
        return obj.transaction.member.get_full_name() or obj.transaction.member.username
    member_name.short_description = 'Member'

    def book_title(self, obj):
        return obj.transaction.book.title
    book_title.short_description = 'Book'

    def amount_display(self, obj):
        return format_html('Rp {:,.0f}', obj.amount)
    amount_display.short_description = 'Amount'

    def status_badge(self, obj):
        colors = {'unpaid': '#D32F2F', 'paid': '#388E3C', 'waived': '#757575'}
        color = colors.get(obj.status, '#757575')
        return format_html('<span style="color:{};font-weight:bold;">{}</span>', color, obj.get_status_display())
    status_badge.short_description = 'Status'
