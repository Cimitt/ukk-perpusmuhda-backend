from django.db import models
from django.conf import settings
from io import BytesIO
from django.core.files import File


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'
        ordering = ['name']

    def __str__(self):
        return self.name


class Book(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = 'available', 'Available'
        UNAVAILABLE = 'unavailable', 'Unavailable'

    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='books'
    )
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=200)
    publisher = models.CharField(max_length=200)
    year_published = models.PositiveIntegerField()
    isbn = models.CharField(max_length=20, unique=True, blank=True, null=True)
    barcode_number = models.CharField(max_length=50, unique=True, blank=True)
    barcode_image = models.ImageField(upload_to='barcodes/', null=True, blank=True)
    cover_image = models.ImageField(upload_to='covers/', null=True, blank=True)
    description = models.TextField(blank=True)
    stock = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.AVAILABLE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Book'
        verbose_name_plural = 'Books'
        ordering = ['title']

    def __str__(self):
        return f"{self.title} — {self.author}"

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        # Generate barcode after first save so we have a PK
        if is_new and not self.barcode_number:
            self.barcode_number = f"LIB{str(self.pk).zfill(8)}"
            self._generate_barcode_image()
            Book.objects.filter(pk=self.pk).update(
                barcode_number=self.barcode_number,
                barcode_image=self.barcode_image.name if self.barcode_image else '',
            )
        elif not self.barcode_image and self.barcode_number:
            self._generate_barcode_image()
            Book.objects.filter(pk=self.pk).update(
                barcode_image=self.barcode_image.name if self.barcode_image else '',
            )

    def _generate_barcode_image(self):
        try:
            import barcode as pybarcode
            from barcode.writer import ImageWriter
            barcode_number = self.barcode_number or f"LIB{str(self.pk).zfill(8)}"
            Code128 = pybarcode.get_barcode_class('code128')
            code = Code128(barcode_number, writer=ImageWriter())
            buffer = BytesIO()
            code.write(buffer, options={'write_text': True})
            filename = f"barcode_{self.pk}.png"
            self.barcode_image.save(filename, File(buffer), save=False)
        except Exception:
            pass

    @property
    def available_stock(self):
        borrowed = self.transactions.filter(status='borrowed').count()
        return max(0, self.stock - borrowed)

    @property
    def average_rating(self):
        reviews = self.reviews.all()
        if not reviews:
            return None
        return round(sum(r.rating for r in reviews) / len(reviews), 1)


class FavoriteBook(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favorite_books'
    )
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Favorite Book'
        verbose_name_plural = 'Favorite Books'
        unique_together = ('user', 'book')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} ♥ {self.book.title}"


class BookReview(models.Model):
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews'
    )
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='reviews')
    review = models.TextField()
    rating = models.PositiveSmallIntegerField(choices=RATING_CHOICES, default=5)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Book Review'
        verbose_name_plural = 'Book Reviews'
        unique_together = ('user', 'book')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} → {self.book.title} ({self.rating}★)"
