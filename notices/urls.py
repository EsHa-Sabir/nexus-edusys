from django.urls import path
from . import views


# ==============================================================================
# NOTICE APP URL ROUTING CONFIGURATION
# ==============================================================================

urlpatterns = [
    
    # --------------------------------------------------------------------------
    # 1. Admin Notice Management Routes
    # --------------------------------------------------------------------------
    path('admin-notices/', views.notice_list_create_view, name='notice_manage'),
    path('admin-notices/<int:pk>/edit/', views.notice_edit_view, name='notice_edit'),
    path('admin-notices/<int:pk>/delete/', views.notice_delete_view, name='notice_delete'),
    
    # --------------------------------------------------------------------------
    # 2. Teacher Notice Management Routes
    # --------------------------------------------------------------------------
    path('teacher-notices/', views.teacher_notice_manage_view, name='teacher_notices'),
    path('teacher-notices/edit/<int:pk>/', views.teacher_notice_edit_view, name='teacher_notice_edit'),
    path('teacher-notices/delete/<int:pk>/', views.teacher_notice_delete_view, name='teacher_notice_delete'),
    
    # Student Notice Board
    path('student-notices/', views.student_notice_board_view, name='student_notices'),
]