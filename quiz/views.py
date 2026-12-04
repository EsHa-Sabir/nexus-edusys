from time import timezone

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from accounts.decorators import role_required
from accounts.models import Role, Student
from quiz.services import submit_student_quiz
from .models import Quiz, QuizQuestion, QuizOption, StudentQuestionResponse, StudentQuizAttempt
from .selectors import get_student_quizzes_with_status, get_teacher_quizzes
from django.core.exceptions import ValidationError

@role_required(allowed_roles=[Role.TEACHER])
def teacher_quizzes_view(request):
    teacher_profile = request.user.teacher_profile
    quizzes = get_teacher_quizzes(teacher_profile)
    return render(request, 'teachers/teacher_quizzes.html', {'quizzes': quizzes})

@role_required(allowed_roles=[Role.TEACHER])
def teacher_create_quiz_view(request):
    teacher_profile = request.user.teacher_profile
    
    if request.method == 'POST':
        title = request.POST.get('title')
        quiz_type = request.POST.get('quiz_type')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        total_marks = request.POST.get('total_marks')
        alloc_id = request.POST.get('alloc_id')
        study_group_id = request.POST.get('study_group_id')
        
        try:
            quiz = Quiz.objects.create(
                title=title,
                quiz_type=quiz_type,
                start_time=start_time,
                end_time=end_time,
                total_marks=total_marks,
                subject_allocation_id=alloc_id if alloc_id else None,
                study_group_id=study_group_id if study_group_id else None
            )
            messages.success(request, "Quiz successfully create ho gaya hai! Ab aap isme questions add kar sakte hain.")
            return redirect('teacher_quiz_questions', quiz_id=quiz.id)
        except Exception as e:
            messages.error(request, f"Error: {e}")
            
    allocations = teacher_profile.subject_allocations.all()
    study_groups = teacher_profile.study_groups.all()
    return render(request, 'teachers/teacher_create_quiz.html', {'allocations': allocations, 'study_groups': study_groups})

@role_required(allowed_roles=[Role.TEACHER])
def teacher_edit_quiz_view(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    teacher_profile = request.user.teacher_profile
    
    if request.method == 'POST':
        quiz.title = request.POST.get('title')
        quiz.quiz_type = request.POST.get('quiz_type')
        quiz.start_time = request.POST.get('start_time')
        quiz.end_time = request.POST.get('end_time')
        quiz.total_marks = request.POST.get('total_marks')
        quiz.save()
        messages.success(request, "Quiz details update ho gayi hain!")
        return redirect('teacher_quizzes')
        
    return render(request, 'teachers/teacher_edit_quiz.html', {'quiz': quiz})

@role_required(allowed_roles=[Role.TEACHER])
def teacher_delete_quiz_view(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    quiz.delete()
    messages.success(request, "Quiz delete ho gaya hai.")
    return redirect('teacher_quizzes')

@role_required(allowed_roles=[Role.TEACHER])
def teacher_quiz_questions_view(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    if request.method == 'POST':
        question_text = request.POST.get('question_text')
        marks = request.POST.get('marks')
        correct_answer = request.POST.get('correct_answer', '')
        
        question = QuizQuestion.objects.create(
            quiz=quiz,
            question_text=question_text,
            marks=marks,
            correct_answer=correct_answer
        )
        
        if quiz.quiz_type in ['Auto-MCQ', 'MCQs']:
            option_texts = request.POST.getlist('option_text[]')
            correct_index = request.POST.get('correct_option')
            
            for idx, opt_text in enumerate(option_texts):
                if opt_text.strip():
                    is_correct = (str(idx) == correct_index)
                    QuizOption.objects.create(
                        question=question,
                        option_text=opt_text,
                        is_correct=is_correct
                    )
                    
        messages.success(request, "Question successfully add kar diya gaya hai!")
        return redirect('teacher_quiz_questions', quiz_id=quiz.id)
        
    questions = quiz.questions.prefetch_related('options').all()
    return render(request, 'teachers/teacher_quiz_questions.html', {'quiz': quiz, 'questions': questions})

@role_required(allowed_roles=[Role.TEACHER])
def teacher_evaluate_quiz_attempts(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    
    if quiz.subject_allocation:
        enrollments = quiz.subject_allocation.class_section.enrollments.filter(enrollment_status='Active')
    elif quiz.study_group:
        enrollments = [map_obj.enrollment for map_obj in quiz.study_group.student_maps.all()]
    else:
        enrollments = []
        
    if request.method == 'POST':
        for enr in enrollments:
            attempt, created = StudentQuizAttempt.objects.get_or_create(
                enrollment=enr,
                quiz=quiz
            )
            marks_key = f"marks_{enr.id}"
            if marks_key in request.POST:
                val = request.POST.get(marks_key)
                if val != '':
                    attempt.obtained_marks = float(val)
                    attempt.evaluated_by_teacher = True
                    attempt.is_submitted = True
                    attempt.save()
                    
        messages.success(request, "Students ke quiz marks aur manual overrides save ho gaye hain!")
        return redirect('teacher_evaluate_quiz_attempts', quiz_id=quiz.id)
        
    attempts_map = {att.enrollment_id: att for att in quiz.attempts.all()}
    students_data = []
    for enr in enrollments:
        students_data.append({
            'enrollment': enr,
            'attempt': attempts_map.get(enr.id)
        })
        
    return render(request, 'teachers/teacher_evaluate_quiz.html', {'quiz': quiz, 'students_data': students_data})










@role_required(allowed_roles=[Role.STUDENT])
def student_quizzes_view(request):
    """Lists all quizzes for the student along with schedule status and quiz marks."""
    student = get_object_or_404(Student, user=request.user)
    enrollment, quiz_items = get_student_quizzes_with_status(student)
    is_active_enrollment = bool(enrollment and enrollment.enrollment_status == 'Active')

    submitted_attempts = [item['attempt'] for item in quiz_items if item['attempt'] and item['attempt'].obtained_marks is not None]
    total_obtained = sum((att.obtained_marks for att in submitted_attempts), 0)
    total_possible = sum((att.quiz.total_marks for att in submitted_attempts), 0)

    context = {
        'student': student,
        'enrollment': enrollment,
        'is_active_enrollment': is_active_enrollment,
        'quiz_items': quiz_items,
        'total_obtained': total_obtained,
        'total_possible': total_possible,
    }
    return render(request, 'students/student_quizzes.html', context)


@role_required(allowed_roles=[Role.STUDENT])
def student_attempt_quiz_view(request, quiz_id):
    """
    Allows a student to attempt an active quiz within start_time and end_time,
    upload paper images/files for Paper-Upload quizzes, or view already submitted marks.
    """
    student = get_object_or_404(Student, user=request.user)
    enrollment, quiz_items = get_student_quizzes_with_status(student)
    matched = next((item for item in quiz_items if item['quiz'].id == quiz_id), None)

    if not matched:
        messages.error(request, "Yeh quiz aapke class section ya study group ke liye available nahi hai.")
        return redirect('student_quizzes')

    quiz = matched['quiz']
    attempt = matched['attempt']
    now = timezone.now()

    # Automatically mark as closed/submitted if time expired and student hadn't submitted
    if now > quiz.end_time and not (attempt and attempt.is_submitted):
        try:
            attempt = submit_student_quiz(
                enrollment=enrollment,
                quiz=quiz,
                post_data=request.POST if request.method == 'POST' else {},
                files_data={},
                force_close=True
            )
            messages.warning(request, "Quiz ka time khatam ho gaya hai; quiz automatically close kar diya gaya hai.")
        except Exception:
            pass

    if request.method == 'POST':
        try:
            attempt = submit_student_quiz(
                enrollment=enrollment,
                quiz=quiz,
                post_data=request.POST,
                files_data=request.FILES,
                force_close=False
            )
            messages.success(request, "Quiz successfully submit ho gaya hai!")
            return redirect('student_attempt_quiz', quiz_id=quiz.id)
        except ValidationError as e:
            messages.error(request, " ".join(e.messages))

    questions = quiz.questions.prefetch_related('options').all()
    responses_map = {}
    if attempt:
        responses_map = {
            r.question_id: r
            for r in StudentQuestionResponse.objects.filter(attempt=attempt)
        }

    question_rows = []
    for q in questions:
        question_rows.append({
            'question': q,
            'response': responses_map.get(q.id),
        })

    is_open = (quiz.start_time <= now <= quiz.end_time) and not (attempt and attempt.is_submitted)

    context = {
        'quiz': quiz,
        'attempt': attempt,
        'question_rows': question_rows,
        'is_open': is_open,
        'is_expired': now > quiz.end_time,
        'is_upcoming': now < quiz.start_time,
        'end_time_iso': quiz.end_time.isoformat(),
    }
    return render(request, 'students/student_attempt_quiz.html', context)