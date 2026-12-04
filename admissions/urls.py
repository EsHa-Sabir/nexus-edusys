from django.urls import path

from . import views


# ==============================================================================
# 1. STUDENT MANAGEMENT URLS
# ==============================================================================

urlpatterns = [
    # Route for registering a new student profile along with their initial admission record
    path('add_student/', views.add_new_student_admission, name='add_student'),
    
    # Route for displaying the filterable and paginated directory of all student records
    path('students_list/', views.student_list_view, name='student_list'),
    
    # Route for deleting an individual student record based on their unique primary key identifier
    path('<int:student_id>/delete/', views.student_delete_view, name='student_delete'),
    
    # Route for modifying an existing student profile and their latest admission details by ID
    path('<int:student_id>/edit/', views.student_update_view, name='student_edit'),
]