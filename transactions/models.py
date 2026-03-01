from django.db import models
from django.conf import settings
from django.utils import timezone


class Transaction(models.Model):
    class Status(models.TextChoices):
        BORROWED = 'borrowed', 'Borrowed'
        RETURNED = 'returned', 'Returned'
        OVERDUE = 'overdue', 'Overdue'

    member = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='transactions'
    )
    book = models.ForeignKey(
        'books.Book', on_delete=models.CASCADE, related_name='transactions'
    )
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='processed_transactions'
    )
    borrow_date = models.DateTimeField(default=timezone.now)
    due_date = models.DateTimeField()
    return_date = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.BORROWED)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Transaction'
        verbose_name_plural = 'Transactions'
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.status.upper()}] {self.member} → {self.book}"

    @property
    def is_overdue(self):
        if self.status == self.Status.BORROWED:
            return timezone.now() > self.due_date
        return False

    @property
    def overdue_days(self):
        if self.is_overdue:
            return (timezone.now().date() - self.due_date.date()).days
        if self.return_date and self.return_date > self.due_date:
            return (self.return_date.date() - self.due_date.date()).days
        return 0

    @property
    def fine_amount(self):
        return max(0, self.overdue_days) * getattr(settings, 'FINE_PER_DAY', 1000)


class Fine(models.Model):
    class Status(models.TextChoices):
        UNPAID = 'unpaid', 'Unpaid'
        PAID = 'paid', 'Paid'
        WAIVED = 'waived', 'Waived'

    transaction = models.OneToOneField(
        Transaction, on_delete=models.CASCADE, related_name='fine'
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.UNPAID)
    paid_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Fine'
        verbose_name_plural = 'Fines'
        ordering = ['-created_at']

    def __str__(self):
        return f"Fine #{self.pk} — {self.transaction.member} (Rp {self.amount:,.0f}) [{self.status}]"
