from django.urls import path
from . import views

urlpatterns = [
    path('teacher/quizzes/', views.teacher_quizzes_view, name='teacher_quizzes'),
    path('teacher/quizzes/create/', views.teacher_create_quiz_view, name='teacher_create_quiz'),
    path('teacher/quizzes/<int:quiz_id>/edit/', views.teacher_edit_quiz_view, name='teacher_edit_quiz'),
    path('teacher/quizzes/<int:quiz_id>/delete/', views.teacher_delete_quiz_view, name='teacher_delete_quiz'),
    path('teacher/quizzes/<int:quiz_id>/questions/', views.teacher_quiz_questions_view, name='teacher_quiz_questions'),
    path('teacher/quizzes/<int:quiz_id>/evaluate/', views.teacher_evaluate_quiz_attempts, name='teacher_evaluate_quiz_attempts'),
    
    path('my-quizzes/', views.student_quizzes_view, name='student_quizzes'),
    path('my-quizzes/<int:quiz_id>/attempt/', views.student_attempt_quiz_view, name='student_attempt_quiz'),
]