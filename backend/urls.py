from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

admin.site.site_header = "Library Social Network"
admin.site.site_title = "Library Admin Portal"
admin.site.index_title = "Library Administration"

urlpatterns = [
    path('admin/', admin.site.urls),
    # API Schema & Docs
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    # API Routes
    path('api/auth/', include('api.accounts.urls')),
    path('api/books/', include('api.books.urls')),
    path('api/transactions/', include('api.transactions.urls')),
    path('api/social/', include('api.social.urls')),
    path('api/reports/', include('api.reports.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
