from django.urls import path
from . import views

urlpatterns = [
    # Admin Exam Terms & Result Oversight
    path('terms/', views.exam_term_list, name='exam_term_list'),
    path('terms/add/', views.add_exam_term, name='add_exam_term'),
    path('terms/edit/<int:pk>/', views.edit_exam_term, name='edit_exam_term'),
    path('terms/delete/<int:pk>/', views.delete_exam_term, name='delete_exam_term'),
    path('oversight/', views.admin_result_oversight_view, name='admin_result_oversight'),
    path('override/<int:enrollment_id>/<int:term_id>/', views.admin_emergency_override_view, name='admin_emergency_override'),
    path('print/<int:enrollment_id>/<int:term_id>/', views.admin_print_single_result_card_view, name='admin_print_single_result'),

    # Teacher Exam Portal
    path('teacher/terms/', views.teacher_exam_term_list_view, name='teacher_exam_terms'),
    path('teacher/terms/<int:term_id>/marks/', views.teacher_exam_marks_entry_view, name='teacher_exam_marks_entry'),

    # Student Exam Results Portal
    path('my-results/', views.student_exam_results_view, name='student_results'),
]