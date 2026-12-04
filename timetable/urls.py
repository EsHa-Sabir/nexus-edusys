from django.urls import path
from . import views

urlpatterns = [
    path('', views.timetable_manager_view, name='timetable_manager'),
    path('add/<int:section_id>/', views.timetable_create_view, name='timetable_create'),
    path('update/<int:pk>/', views.timetable_update_view, name='timetable_update'),
    path('delete/<int:pk>/', views.timetable_delete_view, name='timetable_delete'),
    path('my-timetable/', views.teacher_timetable_view, name='teacher_timetable'),
    # Student weekly timetable route
    path('student-timetable/', views.student_timetable_view, name='student_timetable'),
]