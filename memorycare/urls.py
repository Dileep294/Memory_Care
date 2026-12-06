from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('i18n/', include('django.conf.urls.i18n')),
    path('accounts/', include('accounts.urls', namespace='accounts')),
    path('patients/', include('patients.urls', namespace='patients')),
    path('reminders/', include('reminders.urls', namespace='reminders')),
    path('memories/', include('memories.urls', namespace='memories')),
    path('games/', include('games.urls', namespace='games')),
    path('analytics/', include('analytics.urls', namespace='analytics')),
    path('ai/', include('ai_engine.urls', namespace='ai_engine')),
    path('', include('core.urls', namespace='core')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
