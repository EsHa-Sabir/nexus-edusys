from django.contrib import admin
from .models import (
    Quiz, 
    QuizQuestion, 
    QuizOption, 
    StudentQuizAttempt, 
    StudentQuestionResponse
)

# ============================================================
# 1. INLINES (Quiz ke andar Questions aur Options ke liye)
# ============================================================

class QuizOptionInline(admin.TabularInline):
    model = QuizOption
    extra = 4  # MCQs ke liye by default 4 khali options samne aa jayenge

class QuizQuestionInline(admin.StackedInline):
    model = QuizQuestion
    extra = 1  # Ek naya sawal add karne ke liye khali form


# ============================================================
# 2. QUIZ ADMIN
# ============================================================
@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = (
        'title', 
        'quiz_type', 
        'total_marks', 
        'start_time', 
        'end_time'
    )
    list_filter = (
        'quiz_type', 
        'start_time'
    )
    search_fields = (
        'title',
    )
    ordering = ('-start_time',)
    
    # Inline integration: Quiz banate waqt hi questions bhi sath add ho sakein
    inlines = [QuizQuestionInline]


# ============================================================
# 3. QUIZ QUESTION ADMIN
# ============================================================
@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    list_display = (
        'quiz', 
        'get_short_question', 
        'marks', 
        'correct_answer'
    )
    list_filter = (
        'quiz',
    )
    search_fields = (
        'question_text',
    )
    
    # Inline integration: Sawal ke sath uske options (MCQs) aik hi page par hon
    inlines = [QuizOptionInline]

    def get_short_question(self, obj):
        return f"{obj.question_text[:50]}..."
    get_short_question.short_description = "Question"


# ============================================================
# 4. STUDENT QUIZ ATTEMPT ADMIN
# ============================================================
@admin.register(StudentQuizAttempt)
class StudentQuizAttemptAdmin(main := admin.ModelAdmin): # type: ignore
    list_display = (
        'enrollment', 
        'quiz', 
        'is_submitted', 
        'obtained_marks'
    )
    list_filter = (
        'is_submitted', 
        'quiz'
    )
    search_fields = (
        'enrollment__student__first_name', 
        'enrollment__student__last_name', 
        'quiz__title'
    )
    list_editable = (
        'is_submitted', 
        'obtained_marks'
    )


# ============================================================
# 5. STUDENT QUESTION RESPONSE ADMIN
# ============================================================
@admin.register(StudentQuestionResponse)
class StudentQuestionResponseAdmin(admin.ModelAdmin):
    list_display = (
        'attempt', 
        'question', 
        'student_answer', 
        'marks_awarded'
    )
    list_filter = (
        'question__quiz',
    )
    search_fields = (
        'attempt__enrollment__student__first_name',
    )
    list_editable = (
        'marks_awarded',
    )