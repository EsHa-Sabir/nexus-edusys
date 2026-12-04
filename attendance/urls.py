from django.urls import path

from . import views


# ==============================================================================
# ATTENDANCE URLS
# Routes for managing daily student attendance functionality.
# ==============================================================================

urlpatterns = [
    # Route to mark daily student attendance records[cite: 11]
    path('daily-attendance/', views.mark_daily_attendance, name='mark_daily_attendance'),
    
    # Student attendance history route
    path('my-attendance/', views.student_attendance_view, name='student_attendance'),
]