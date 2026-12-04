from django.urls import path
from . import views


# ==============================================================================
# EXAM APP URL ROUTING CONFIGURATION
# ==============================================================================

urlpatterns = [
    
    # --------------------------------------------------------------------------
    # 1. Exam Term Management Routes
    # --------------------------------------------------------------------------
    
    # Route for listing, searching, filtering, and performing bulk deletions of exam terms[cite: 12]
    path('terms/', views.exam_term_list, name='exam_term_list'),
    
    # Route for creating and registering a new exam term record[cite: 12]
    path('terms/add/', views.add_exam_term, name='add_exam_term'),
    
    # Route for updating an existing exam term record identified by its primary key[cite: 12]
    path('terms/<int:pk>/edit/', views.edit_exam_term, name='edit_exam_term'),
    
    # Route for permanently deleting a specific exam term record by its primary key[cite: 12]
    path('terms/<int:pk>/delete/', views.delete_exam_term, name='delete_exam_term'),

    # --------------------------------------------------------------------------
    # 2. Exam Result Oversight & Operations Routes
    # --------------------------------------------------------------------------
    
    # Route for the administrative result oversight dashboard and filtering interface[cite: 12]
    path('results/', views.admin_result_oversight_view, name='admin_result_oversight'),
    
    # Route for executing emergency mark overrides for a student's specific enrollment and exam term[cite: 12]
    path('results/override/<int:enrollment_id>/<int:term_id>/', views.admin_emergency_override_view, name='admin_emergency_override'),
    
    # Route for generating and rendering an individual student's professional printable result card[cite: 12]
    path('results/print/student/<int:enrollment_id>/<int:term_id>/', views.admin_print_single_result_card_view, name='admin_print_single_result'),

    # --------------------------------------------------------------------------
    # 3. Teacher Portal Exam Routes
    # --------------------------------------------------------------------------
    
    # Route for viewing exam terms accessible to teachers[cite: 12]
    path('teacher/exam-terms/', views.teacher_exam_term_list_view, name='teacher_exam_terms'),
    
    # Route for entering and editing student exam marks by teachers[cite: 12]
    path('teacher/exam-terms/<int:term_id>/marks/', views.teacher_exam_marks_entry_view, name='teacher_exam_marks_entry'),

]