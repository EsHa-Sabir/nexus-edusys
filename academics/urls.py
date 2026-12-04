from django.urls import path
from . import views

urlpatterns = [
    
    # Academic Year
    path('academic-years/', views.academic_year_list, name='academic_year_list'),
    path('academic-years/add/', views.academic_year_create, name='academic_year_create'),
    path('academic-years/<int:pk>/edit/', views.academic_year_update, name='academic_year_update'),
    path('academic-years/<int:pk>/delete/', views.academic_year_delete, name='academic_year_delete'),

    # Class
    path('classes/', views.class_list, name='class_list'),
    path('classes/add/', views.class_create, name='class_create'),
    path('classes/<int:pk>/edit/', views.class_update, name='class_update'),
    path('classes/<int:pk>/delete/', views.class_delete, name='class_delete'),

    # Section
    path('sections/', views.section_list, name='section_list'),
    path('sections/add/', views.section_create, name='section_create'),
    path('sections/<int:pk>/edit/', views.section_update, name='section_update'),
    path('sections/<int:pk>/delete/', views.section_delete, name='section_delete'),

    # Subject
    path('subjects/', views.subject_list, name='subject_list'),
    path('subjects/add/', views.subject_create, name='subject_create'),
    path('subjects/<int:pk>/edit/', views.subject_update, name='subject_update'),
    path('subjects/<int:pk>/delete/', views.subject_delete, name='subject_delete'),

    # Class Section
    path('class-sections/', views.class_section_list, name='class_section_list'),
    path('class-sections/add/', views.class_section_create, name='class_section_create'),
    path('class-sections/<int:pk>/edit/', views.class_section_update, name='class_section_update'),
    path('class-sections/<int:pk>/delete/', views.class_section_delete, name='class_section_delete'),

    # Enrollment
    path('enrollments/', views.enrollment_list, name='enrollment_list'),
    path('enrollments/add/', views.enrollment_create, name='enrollment_create'),
    path('enrollments/<int:pk>/edit/', views.enrollment_update, name='enrollment_update'),
    path('enrollments/<int:pk>/delete/', views.enrollment_delete, name='enrollment_delete'),

    # Subject Allocation
    path('subject-allocations/', views.subject_allocation_list, name='subject_allocation_list'),
    path('subject-allocations/add/', views.subject_allocation_create, name='subject_allocation_create'),
    path('subject-allocations/<int:pk>/edit/', views.subject_allocation_update, name='subject_allocation_update'),
    path('subject-allocations/<int:pk>/delete/', views.subject_allocation_delete, name='subject_allocation_delete'),

    # Study Group
    path('study-groups/', views.study_group_list, name='study_group_list'),
    path('study-groups/add/', views.study_group_create, name='study_group_create'),
    path('study-groups/<int:pk>/edit/', views.study_group_update, name='study_group_update'),
    path('study-groups/<int:pk>/delete/', views.study_group_delete, name='study_group_delete'),

    # Student Group Mapping
    path('student-group-maps/', views.student_group_map_list, name='student_group_map_list'),
    path('student-group-maps/add/', views.student_group_map_create, name='student_group_map_create'),
    path('student-group-maps/<int:pk>/edit/', views.student_group_map_update, name='student_group_map_update'),
    path('student-group-maps/<int:pk>/delete/', views.student_group_map_delete, name='student_group_map_delete'),


    # Promotion
    path('run-promotion/', views.run_annual_promotion, name='run_annual_promotion'),
    
    
    # Student Subjects
    path('my-subjects/', views.student_subjects_view, name='student_subjects'),
    
   
]
