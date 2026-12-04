from django.conf import settings
from django.db import models

from academics.models import Class, ClassSection
from accounts.models import Student, Teacher


# ==============================================================================
# SECTION 1: NOTICE MODEL (Core Announcement & Message Details)
# ==============================================================================

class Notice(models.Model):
    """
    Represents the core announcement message created by an authorized sender
    (such as an Administrator or Teacher), including its title, body, and priority.
    """

    class Priority(models.TextChoices):
        HIGH = 'High', 'High'
        NORMAL = 'Normal', 'Normal'
        LOW = 'Low', 'Low'

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_notices'
    )
    title = models.CharField(max_length=255)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.NORMAL
    )

    def __str__(self):
        """String representation displaying notice title and sender email."""
        return f"{self.title} by {self.sender.email}"


# ==============================================================================
# SECTION 2: NOTICE DISTRIBUTION MODEL (Flexible Recipient Targeting)
# ==============================================================================

class NoticeDistribution(models.Model):
    """
    Manages targeted distribution rules for a notice, allowing announcements
    to be broadcasted to specific roles, classes, sections, or individual users.
    """

    class TargetType(models.TextChoices):
        ALL = 'ALL', 'Overall School'
        ALL_TEACHERS = 'ALL_TEACHERS', 'All Teachers'
        ALL_STUDENTS = 'ALL_STUDENTS', 'All Students'
        CLASS = 'CLASS', 'Specific Class'
        CLASS_SECTION = 'CLASS_SECTION', 'Specific Class Section'
        STUDENT = 'STUDENT', 'Specific Student / Weak Student'
        TEACHER = 'TEACHER', 'Specific Teacher'
        CLASS_TEACHERS = 'CLASS_TEACHERS', 'All Teachers of a Class'
        CLASS_TEACHER_ONLY = 'CLASS_TEACHER_ONLY', 'Class Teacher of Section'
        ALL_TAUGHT_SECTIONS = 'ALL_TAUGHT_SECTIONS', 'All Class Sections I Teach'

    notice = models.ForeignKey(
        Notice,
        on_delete=models.CASCADE,
        related_name='distributions'
    )
    target_type = models.CharField(
        max_length=50,
        choices=TargetType.choices
    )
    target_id = models.IntegerField(null=True, blank=True)

    def get_target_display_name(self):
        """
        Dynamic Target Name Resolver:
        Returns descriptive specific names for both Admin and Teacher notice panels.
        """
        tt = self.target_type
        tid = self.target_id

        if tt == 'ALL':
            return "Overall School"
        elif tt == 'ALL_TEACHERS':
            return "All Teachers"
        elif tt == 'ALL_STUDENTS':
            return "All Students"
        elif tt == 'ALL_TAUGHT_SECTIONS':
            return "All Class Sections I Teach"
        elif tt == 'CLASS' and tid:
            cls = Class.objects.filter(id=tid).first()
            return f"Class: {cls.class_name}" if cls else "Specific Class"
        elif tt in ['CLASS_SECTION', 'CLASS_TEACHER_ONLY'] and tid:
            sec = ClassSection.objects.filter(id=tid).select_related('class_level', 'section').first()
            return f"Section: {sec}" if sec else "Specific Class Section"
        elif tt == 'STUDENT' and tid:
            stu = Student.objects.filter(models.Q(id=tid) | models.Q(user_id=tid)).first()
            if stu:
                enr = stu.enrollments.filter(academic_year__is_active=True).first()
                sec_str = f" ({enr.class_section})" if enr and enr.class_section else ""
                return f"Student: {stu.first_name} {stu.last_name}{sec_str}"
            return "Specific Student"
        elif tt == 'TEACHER' and tid:
            tch = Teacher.objects.filter(models.Q(id=tid) | models.Q(user_id=tid)).first()
            return f"Teacher: {tch.first_name} {tch.last_name}" if tch else "Specific Teacher"
        elif tt == 'CLASS_TEACHERS' and tid:
            cls = Class.objects.filter(id=tid).first()
            return f"Teachers of {cls.class_name}" if cls else "Class Teachers"

        return self.get_target_type_display()

    def __str__(self):
        """String representation showing notice title, target type, and target ID."""
        return f"Notice: {self.notice.title} -> Target: {self.target_type} ({self.target_id})"