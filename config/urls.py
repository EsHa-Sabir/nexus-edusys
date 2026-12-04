"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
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
from django.contrib import admin
from django.urls import include, path

# For serving media files during development
from django.conf.urls.static import static
from config import settings

urlpatterns = [
    path('secret-backend-portal-99/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('students/', include('admissions.urls')),
    path('academics/', include('academics.urls')),
    path('exams/', include('exams.urls')),
    path('timetable/', include('timetable.urls')),
    path('notices/', include('notices.urls')),
    path('finance/', include('finance.urls')),
    path('attendance/', include('attendance.urls')),
    path('quiz/', include('quiz.urls')),
    
]



# Serving media files during development
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
    
