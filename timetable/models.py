from django.db import models
from django.core.exceptions import ValidationError


# ==============================================================================
# 1. TIMETABLE MODEL (Strictly according to ERD)
# ==============================================================================

class Timetable(models.Model):
    """
    Represents individual period schedules for class sections or elective study groups,
    enforced with validation rules for time overlaps, teacher clashes, and class teacher constraints.
    """
    
    # Enumeration choices to maintain standardized day names across the academic week
    class Days(models.TextChoices):
        MONDAY = 'Monday', 'Monday'
        TUESDAY = 'Tuesday', 'Tuesday'
        WEDNESDAY = 'Wednesday', 'Wednesday'
        THURSDAY = 'Thursday', 'Thursday'
        FRIDAY = 'Friday', 'Friday'
        SATURDAY = 'Saturday', 'Saturday'

    # Foreign key to Subject Allocation for regular or compulsory classes
    subject_allocation = models.ForeignKey(
        'academics.SubjectAllocation', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='timetables'
    )
    
    # Foreign key to Study Group for elective/group classes (e.g., 9th/10th grades)
    study_group = models.ForeignKey(
        'academics.StudyGroup', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='timetables'
    )
    
    # Day of the week for the scheduled period slot
    day = models.CharField(
        max_length=15, 
        choices=Days.choices
    )
    
    # Sequence number of the period within the day (e.g., 1, 2, 3, 4...)
    period_number = models.PositiveSmallIntegerField()
    
    # Scheduled start time of the period slot
    start_time = models.TimeField()
    
    # Scheduled end time of the period slot
    end_time = models.TimeField()
    def clean(self):
        """
        Performs custom validation checks to maintain scheduling integrity, 
        preventing time overlaps, teacher conflicts, and protocol violations.
        """
        super().clean()

        # 1. Mutually Exclusive Validation: Ensure either subject allocation or study group is selected, but not both
        if self.subject_allocation and self.study_group:
            raise ValidationError("Select only one target at a time: Either 'Subject Allocation' or 'Study Group', not both.")
        if not self.subject_allocation and not self.study_group:
            raise ValidationError("Either 'Subject Allocation' or 'Study Group' must be provided to assign a timetable slot.")

        # 2. Time Logic Validation: Verify that start time precedes end time
        if self.start_time and self.end_time:
            if self.start_time >= self.end_time:
                raise ValidationError({
                    'end_time': "The period end time cannot be earlier than or equal to the start time."
                })

        # Resolve the instructor entity based on whether a subject allocation or study group is assigned
        teacher = self.subject_allocation.teacher if self.subject_allocation else self.study_group.teacher
        
        # 3. First Period Strict Validation: Ensure the class teacher is assigned to the first period
        if self.period_number == 1 and self.subject_allocation:
            class_section = self.subject_allocation.class_section
            if class_section and class_section.class_teacher:
                class_incharge = class_section.class_teacher
                if teacher != class_incharge:
                    raise ValidationError({
                        'period_number': f"Strict Rule: The class incharge for ({class_section}) is {class_incharge}. The first period (Period 1) must always be assigned to the class incharge."
                    })

        # =====================================================================
        # 4. STRICT CLASS SECTION PERIOD, OVERLAP & CHRONOLOGICAL CHECKS
        # =====================================================================
        if self.start_time and self.end_time:
            
            class_section = self.subject_allocation.class_section if self.subject_allocation else None
            class_level = self.study_group.class_level if self.study_group else (class_section.class_level if class_section else None)

            # Is class section ya level ke liye is din ke tamam existing periods fetch karein
            if class_section:
                alloc_ids = class_section.subject_allocations.values_list('id', flat=True)
                existing_class_periods = Timetable.objects.filter(
                    models.Q(subject_allocation_id__in=alloc_ids) |
                    models.Q(study_group__class_level=class_level),
                    day=self.day
                ).exclude(pk=self.pk)
            elif class_level:
                existing_class_periods = Timetable.objects.filter(
                    models.Q(subject_allocation__class_section__class_level=class_level) |
                    models.Q(study_group__class_level=class_level),
                    day=self.day
                ).exclude(pk=self.pk)
            else:
                existing_class_periods = Timetable.objects.none()

            for ep in existing_class_periods:
                target_name = ep.subject_allocation.subject.subject_name if ep.subject_allocation else ep.study_group.group_name

                # A. Period Number Collision Check
                if self.period_number == ep.period_number:
                    raise ValidationError({
                        'period_number': f"Period Conflict Error: Is class section ke liye {self.day} ko Period {self.period_number} pehle hi '{target_name}' ke taur par assign ho chuka hai!"
                    })

                # B. Time Overlap Check
                if self.start_time < ep.end_time and self.end_time > ep.start_time:
                    raise ValidationError({
                        'start_time': f"Time Overlap Conflict: Yeh time slot ({self.start_time} - {self.end_time}) pehle se scheduled Period {ep.period_number} ('{target_name}': {ep.start_time} - {ep.end_time}) ke sath overlap kar raha hai."
                    })

                # C. Chronological Order Check (Tarteeb ki qaid)
                if self.period_number > ep.period_number and self.start_time < ep.end_time:
                    raise ValidationError({
                        'start_time': f"Chronological Order Error: Period {self.period_number} ka start time ({self.start_time}), pehle wale Period {ep.period_number} ke end time ({ep.end_time}) ke baad hona chahiye."
                    })
                
                if self.period_number < ep.period_number and self.end_time > ep.start_time:
                    raise ValidationError({
                        'end_time': f"Chronological Order Error: Period {self.period_number} ka end time ({self.end_time}), baad wale Period {ep.period_number} ke start time ({ep.start_time}) se pehle hona chahiye."
                    })

            # (B) Teacher Schedule & Conflict Validation
            if teacher:
                existing_teacher_periods = Timetable.objects.filter(
                    models.Q(subject_allocation__teacher=teacher) | models.Q(study_group__teacher=teacher),
                    day=self.day
                ).exclude(pk=self.pk)

                for tp in existing_teacher_periods:
                    if self.start_time < tp.end_time and self.end_time > tp.start_time:
                        target_class = tp.subject_allocation.class_section if tp.subject_allocation else tp.study_group.class_level
                        raise ValidationError({
                            'start_time': f"Teacher Schedule Conflict: Teacher '{teacher}' is already assigned to another class ({target_class}) during this time slot ({tp.start_time} - {tp.end_time})."
                        })
    def save(self, *args, **kwargs):
        """
        Triggers full model validation before persisting the record to the database.
        """
        self.full_clean()
        super().save(*args, **kwargs)
    
    class Meta:
        constraints = [
            # Constraint 1: Prevent duplicate period numbers for the same subject allocation on a specific day
            models.UniqueConstraint(
                fields=['subject_allocation', 'day', 'period_number'],
                name='unique_subject_allocation_day_period'
            ),
            # Constraint 2: Prevent duplicate period numbers for the same study group on a specific day
            models.UniqueConstraint(
                fields=['study_group', 'day', 'period_number'],
                name='unique_study_group_day_period'
            ),
        ]

    def __str__(self):
        """
        Return a readable string representation for administrative tracking and user interfaces.
        """
        target = self.subject_allocation if self.subject_allocation else self.study_group
        return f"{target} | {self.day} | {self.start_time} - {self.end_time}"