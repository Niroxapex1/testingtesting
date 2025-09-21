"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.contrib import admin
from django.urls import path,include
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('account/', include('apps.account.urls')),
    path('course/', include('apps.course.urls')),
    path('ai/', include('apps.ai.urls')),
    path('api/', include('apps.ai.urls')),  # API endpoints also available under /api/
    path('assessment/', include('apps.assessment.urls')),
    path('conversations/', include('apps.conversations.urls')),
    path('dashboard/', include('apps.dashboard.urls')),
    # Add a root URL pattern to avoid homepage errors
    path('', include('apps.home.urls')),  # Ensure apps/home/urls.py exists
] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT) + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
