from django.db import models
from django.core.exceptions import ValidationError

class Quiz(models.Model):
    class QuizType(models.TextChoices):
        PHYSICAL = 'Physical', 'Physical (Manual Entry)'
        AUTO_MCQ = 'Auto-MCQ', 'Auto-MCQ (Instant Evaluation)'
        ONLINE_QA = 'Online-QA', 'Online Q&A (Auto + Manual Override)'
        PAPER_UPLOAD = 'Paper-Upload', 'Paper Upload (File Submission)'

    study_group = models.ForeignKey(
        'academics.StudyGroup', 
        on_delete=models.CASCADE, 
        null=True, blank=True, 
        related_name='quizzes'
    )
    subject_allocation = models.ForeignKey(
        'academics.SubjectAllocation', 
        on_delete=models.CASCADE, 
        null=True, blank=True, 
        related_name='quizzes'
    )
    
    title = models.CharField(max_length=255)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    total_marks = models.DecimalField(max_digits=5, decimal_places=2)
    quiz_type = models.CharField(max_length=30, choices=QuizType.choices, default=QuizType.AUTO_MCQ)
    
    def clean(self):
        super().clean()
        if self.subject_allocation and self.study_group:
           raise ValidationError("Ek quiz ya toh poori class (Subject Allocation) ka ho sakta hai ya kisi specific Study Group ka.")
        if not self.subject_allocation and not self.study_group:
           raise ValidationError("Quiz ke liye Subject Allocation ya Study Group lazmi select karein.")
        if self.start_time and self.end_time and self.start_time >= self.end_time:
           raise ValidationError({"end_time": "Quiz ka end time start time ke baad hona chahiye."})

    def __str__(self):
        return f"{self.title} ({self.quiz_type})"


class QuizQuestion(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    question_text = models.TextField()
    correct_answer = models.TextField(null=True, blank=True) # Subjective / Q&A reference answer
    marks = models.DecimalField(max_digits=5, decimal_places=2)

    def __str__(self):
        return f"Q: {self.question_text[:40]}"


class QuizOption(models.Model):
    question = models.ForeignKey(QuizQuestion, on_delete=models.CASCADE, related_name='options')
    option_text = models.CharField(max_length=255)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.option_text} {'(Correct)' if self.is_correct else ''}"


class StudentQuizAttempt(models.Model):
    enrollment = models.ForeignKey('academics.Enrollment', on_delete=models.CASCADE, related_name='quiz_attempts')
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='attempts')
    is_submitted = models.BooleanField(default=False)
    obtained_marks = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    submission_file = models.FileField(upload_to='quiz_papers/', null=True, blank=True) # Paper Upload type ke liye
    evaluated_by_teacher = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['enrollment', 'quiz'], name='unique_student_quiz_attempt')
        ]

    def __str__(self):
        return f"{self.enrollment.student} - {self.quiz.title}"


class StudentQuestionResponse(models.Model):
    attempt = models.ForeignKey(StudentQuizAttempt, on_delete=models.CASCADE, related_name='responses')
    question = models.ForeignKey(QuizQuestion, on_delete=models.CASCADE, related_name='student_responses')
    student_answer = models.TextField(null=True, blank=True)
    marks_awarded = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"Response for Q{self.question.id}"