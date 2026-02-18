from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('apps.users.urls')),
    path('api/analysis/', include('apps.analysis.urls')),
    path('api/recommendations/', include('apps.recommendations.urls')),
    path('api/chat/', include('apps.chat.urls')),
]
