from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    # ==============================================================================
    # SECTION 1: AUTHENTICATION & DASHBOARD URLS
    # Routes for user login, dashboard landing pages, and session logout.
    # ==============================================================================
    
    # Route for user login functionality
    path('login/', views.login_view, name='login'),
    
    # Route for the main administrative dashboard view
    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
 
    
    # Route to terminate the user session and log out
    path('logout/', views.logout_view, name='logout'),

    # ==============================================================================
    # SECTION 2: BUILT-IN PASSWORD RESET URLS
    # Django auth views for handling forgot password and reset token flows.
    # ==============================================================================
    
    # Initial view for requesting a password reset email
    path(
        'password-reset/', 
        auth_views.PasswordResetView.as_view(template_name='accounts/password_reset_form.html'), 
        name='password_reset'
    ),
    
    # Confirmation page displayed after a password reset request has been successfully submitted
    path(
        'password-reset/done/', 
        auth_views.PasswordResetDoneView.as_view(template_name='accounts/password_reset_done.html'), 
        name='password_reset_done'
    ),
    
    # View where users enter a new password using the unique token and user ID link
    path(
        'password-reset-confirm/<uidb64>/<token>/', 
        auth_views.PasswordResetConfirmView.as_view(template_name='accounts/password_reset_confirm.html'), 
        name='password_reset_confirm'
    ),
    
    # Final success page notifying the user that their password has been changed successfully
    path(
        'password-reset-complete/', 
        auth_views.PasswordResetCompleteView.as_view(template_name='accounts/password_reset_complete.html'), 
        name='password_reset_complete'
    ),

    # ==============================================================================
    # SECTION 3: TEACHER MANAGEMENT URLS
    # Routes for listing, adding, updating, and removing teacher records.
    # ==============================================================================
    
    # Route to view and filter the list of teachers
    path('teachers/teacher_list', views.teacher_list_view, name='teacher_list'),
    
    # Route to register and add a new teacher profile
    path('teachers/add_teacher', views.add_teacher_view, name='add_teacher'),
    
    # Route to update an existing teacher record by primary key
    path('teachers/edit_teacher/<int:pk>/', views.teacher_edit_view, name='edit_teacher'),
    
    # Route to delete an existing teacher record by primary key
    path('teachers/delete_teacher/<int:pk>/', views.teacher_delete_view, name='delete_teacher'),

    # ==============================================================================
    # SECTION 4: ADMINISTRATOR PROFILE & MANAGEMENT URLS
    # Routes for admin profile settings, admin listings, and CRUD operations.
    # ==============================================================================
    
    # Route to manage the current administrator's profile and avatar settings
    path('profile/', views.admin_profile_view, name='admin_profile'),
    
    # Route to view and filter the list of all administrators
    path('admins/', views.admin_list_view, name='admin_list'),
    
    # Route to register and add a new administrator profile
    path('admins/add/', views.add_admin_view, name='add_admin'),
    
    # Route to update an existing administrator record by primary key
    path('admins/edit/<int:pk>/', views.edit_admin_view, name='edit_admin'),
    
    # Route to delete an existing administrator record by primary key
    path('admins/delete/<int:pk>/', views.delete_admin_view, name='delete_admin'),

    # ==============================================================================
    # SECTION 5: SECURITY SETTINGS URLS
    # Route for managing user security preferences and active password changes.
    # ==============================================================================
    
    # Route for managing user security preferences and active password changes
    path('security-settings/', views.security_settings_view, name='security_settings'),

    # ==============================================================================
    # SECTION 6: TEACHER PORTAL URLS
    # Routes dedicated to teacher dashboard, profile management, and student lists.
    # ==============================================================================
    
    # Route for the primary teacher dashboard
    path('teacher/dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    
    # Route for updating teacher profile details
    path('teacher/profile/update/', views.teacher_profile, name='teacher_profile'),
    
    # Route to view active students enrolled in a specific class section
    path('class/<int:class_section_id>/students/', views.teacher_class_students_view, name='teacher_class_students'),
    
    # Route to view teacher's assigned classes and subjects
    path('teacher/assigned-classes/', views.teacher_assigned_classes_view, name='teacher_assigned_classes'),
    
    
    path('student/profile/', views.student_profile_view, name='student_profile'),
    
    # urls.py
path('student/dashboard/', views.student_dashboard_view, name='student_dashboard'),
]