from decimal import Decimal

from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Quiz, QuizQuestion, QuizOption, StudentQuizAttempt, StudentQuestionResponse

@transaction.atomic
def create_quiz_with_questions(data, questions_data, teacher_profile):
    """Teacher ke zariye naya quiz aur uske questions/options create karta hai."""
    quiz = Quiz.objects.create(**data)
    
    for q_data in questions_data:
        options = q_data.pop('options', [])
        question = QuizQuestion.objects.create(quiz=quiz, **q_data)
        
        for opt_text, is_correct in options:
            QuizOption.objects.create(question=question, option_text=opt_text, is_correct=is_correct)
            
    return quiz

@transaction.atomic
def override_student_marks(attempt_id, new_total_marks, question_overrides=None):
    """Teacher ko subjective ya auto-checked quiz ke marks manual override karne ki ijazat deta hai."""
    attempt = StudentQuizAttempt.objects.get(id=attempt_id)
    attempt.obtained_marks = new_total_marks
    attempt.save()

    if question_overrides:
        for resp_id, marks in question_overrides.items():
            response = StudentQuestionResponse.objects.get(id=resp_id)
            response.marks_awarded = marks
            response.save()
            
    return attempt






def _evaluate_mcq_question(question, selected_option_id):
    """Returns marks awarded for an MCQ question."""
    if not selected_option_id:
        return Decimal('0.00'), None
    option = question.options.filter(id=selected_option_id).first()
    if not option:
        return Decimal('0.00'), None
    awarded = question.marks if option.is_correct else Decimal('0.00')
    return awarded, option.option_text


def _evaluate_qa_question(question, answer_text):
    """
    Auto-grades Online Q&A against reference answer when present.
    Awards full marks on exact match, half marks if key words overlap,
    and allows teacher manual override later.
    """
    cleaned_ans = (answer_text or '').strip()
    ref_ans = (question.correct_answer or '').strip()
    if not cleaned_ans:
        return Decimal('0.00')
    if not ref_ans:
        return Decimal('0.00')

    if cleaned_ans.lower() == ref_ans.lower():
        return question.marks

    ref_tokens = {w.strip('.,!?').lower() for w in ref_ans.split() if len(w.strip('.,!?')) > 2}
    ans_tokens = {w.strip('.,!?').lower() for w in cleaned_ans.split() if len(w.strip('.,!?')) > 2}
    if ref_tokens and len(ref_tokens & ans_tokens) >= max(1, len(ref_tokens) // 2):
        return (question.marks / Decimal('2')).quantize(Decimal('0.01'))

    return Decimal('0.00')


@transaction.atomic
def submit_student_quiz(*, enrollment, quiz, post_data, files_data, force_close=False):
    """
    Submits and evaluates a student's quiz attempt while enforcing start_time
    and end_time boundaries (unless auto-closing after end_time).
    """
    now = timezone.now()
    if not force_close:
        if now < quiz.start_time:
            raise ValidationError("Yeh quiz abhi shuru nahi hua hai.")
        if now > quiz.end_time:
            raise ValidationError("Is quiz ka time khatam ho chuka hai; quiz automatically close ho gaya hai.")

    attempt, _ = StudentQuizAttempt.objects.get_or_create(
        enrollment=enrollment,
        quiz=quiz
    )

    if attempt.is_submitted and not force_close:
        raise ValidationError("Aap yeh quiz pehle hi submit kar chuke hain.")

    if quiz.quiz_type == Quiz.QuizType.PAPER_UPLOAD:
        uploaded_file = files_data.get('submission_file')
        if not uploaded_file and not force_close:
            raise ValidationError("Paper ki image ya file upload karna lazmi hai.")
        if uploaded_file:
            attempt.submission_file = uploaded_file
        attempt.is_submitted = True
        attempt.save()
        return attempt

    total_awarded = Decimal('0.00')
    questions = quiz.questions.prefetch_related('options').all()

    for question in questions:
        response, _ = StudentQuestionResponse.objects.get_or_create(
            attempt=attempt,
            question=question
        )

        if quiz.quiz_type == Quiz.QuizType.AUTO_MCQ:
            selected_opt_id = post_data.get(f"q_{question.id}")
            awarded, opt_label = _evaluate_mcq_question(question, selected_opt_id)
            response.student_answer = opt_label or ''
            response.marks_awarded = awarded
            response.save()
            total_awarded += awarded

        elif quiz.quiz_type == Quiz.QuizType.ONLINE_QA:
            ans_text = post_data.get(f"q_{question.id}", '')
            awarded = _evaluate_qa_question(question, ans_text)
            response.student_answer = ans_text
            response.marks_awarded = awarded
            response.save()
            total_awarded += awarded

    attempt.obtained_marks = total_awarded
    attempt.is_submitted = True
    attempt.save()
    return attempt