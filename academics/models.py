from django.db import models
from django.core.exceptions import ValidationError

from accounts.validators import title_case
from .validators import (
    validate_academic_year_format, 
    validate_active_profile, 
    validate_next_academic_year
)


# =====================================================================
# SECTION A: CORE ACADEMIC INFRASTRUCTURE
# This section contains foundational models like Years, Classes, 
# Sections, and Subjects which build the base of the school system.
# =====================================================================

class AcademicYear(models.Model):
    """
    Manages the school sessions (e.g., "2023-2024"). 
    Controls which session is currently active for enrollments and attendance.
    """
    year_code = models.CharField(
        max_length=20, 
        unique=True, 
        validators=[validate_academic_year_format]
    )
    is_active = models.BooleanField(default=False)

    class Meta:
        constraints = [
            # Database Level Hard Stop: Ensures only one active session exists at any given time.
            models.UniqueConstraint(
                fields=['is_active'],
                condition=models.Q(is_active=True),
                name='unique_active_academic_year',
                violation_error_message="Only one academic year can be active at a time. An active academic year already exists."
            )
        ]

    def clean(self):
        super().clean()

        # 1. PREVENT DIRECT DEACTIVATION: 
        # Prevent admins from directly turning an active year to inactive to avoid breaking the system flow.
        if self.pk:
            original = AcademicYear.objects.get(pk=self.pk)
            # If the year was previously active and the admin is trying to deactivate it
            if original.is_active and not self.is_active:
                raise ValidationError({
                    'is_active': "You cannot directly deactivate an active Academic Year! This will halt system attendance and enrollments. Run the Student Promotion process to start a new year."
                })

        # 2. Chronological Sequence Check:
        # Ensures the new academic year follows a logical sequence.
        latest_year = AcademicYear.objects.exclude(pk=self.pk).order_by('-year_code').first()
        if latest_year and not self.pk:
            validate_next_academic_year(latest_year.year_code, self.year_code)

    def save(self, *args, **kwargs):
        # Enforce validation before saving to the database
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.year_code


class Class(models.Model):
    """
    Stores the base classes (Grades) available in the school (e.g., Nursery to Tenth).
    """
    class classNameChoices(models.TextChoices):
        NURSERY = 'Nursery', 'Nursery'
        PREP = 'Prep', 'Prep'
        FIRST = 'One', 'One'
        SECOND = 'Two', 'Two'
        THIRD = 'Three', 'Three'
        FOURTH = 'Four', 'Four'
        FIFTH = 'Five', 'Five'
        SIXTH = 'Six', 'Six'
        SEVENTH = 'Seven', 'Seven'
        EIGHTH = 'Eight', 'Eight'
        NINTH = 'Nine', 'Nine'
        TENTH = 'Ten', 'Ten'
        
    class_name = models.CharField(max_length=50, unique=True, choices=classNameChoices.choices)
    
    class Meta:
        verbose_name = "Class"
        verbose_name_plural = "Classes"
    
    def __str__(self):
        return f"{self.class_name}"
    
    
class Section(models.Model):
    """
    Stores the sections available for classes (e.g., 'A', 'B', 'Rose').
    """
    section_name = models.CharField(max_length=50, unique=True)
    
    def clean(self):
        super().clean()
        if self.section_name:
            # Strip extra whitespaces and convert to uppercase automatically (e.g., 'a' -> 'A')
            self.section_name = self.section_name.strip().upper()
            
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.section_name}"
    
    
class Subject(models.Model):
    """
    Stores all subjects taught in the institution, categorized as Compulsory or Elective.
    """
    class SubjectType(models.TextChoices):
        COMPULSORY = 'Compulsory', 'Compulsory'
        ELECTIVE = 'Elective', 'Elective'
        
    subject_name = models.CharField(max_length=100, unique=True)
    subject_type = models.CharField(
        max_length=20, 
        choices=SubjectType.choices, 
        default=SubjectType.COMPULSORY
    )

    def save(self, *args, **kwargs):
        # Ensure the subject name is always cleanly formatted in Title Case before saving
        self.subject_name = title_case(self.subject_name.strip())
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.subject_name}"


class ClassSection(models.Model):
    """
    Junction Table: Links a Base Class with a specific Section (e.g., 'Class Nine' + 'Section A').
    Also manages the assignment of the Class In-charge (Class Teacher).
    """
    class_level = models.ForeignKey(
        Class, 
        on_delete=models.CASCADE, 
        related_name="class_sections"
    )
    section = models.ForeignKey(
        Section, 
        on_delete=models.CASCADE, 
        related_name="class_sections"
    )
    class_teacher = models.OneToOneField(
        "accounts.Teacher", 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name="managed_class"
    )
    
    def clean(self):
        super().clean()
        # Verify that the assigned class teacher has an active profile
        validate_active_profile(self.class_teacher)
  
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        
    class Meta:
        constraints = [
            # Ensure the same class and section combination isn't duplicated
            models.UniqueConstraint(fields=["class_level", "section"], name="unique_class_section"),
        ]
    
    def __str__(self):
        return f"{self.class_level.class_name} - {self.section.section_name}"
   

# =====================================================================
# SECTION B: STUDENT ENROLLMENT
# Handles yearly student admissions, promotions, and class seat bookings.
# =====================================================================

class Enrollment(models.Model):
    """
    Represents a student's enrollment into a specific Class-Section for a given Academic Year.
    """
    class EnrollmentStatus(models.TextChoices):
        ACTIVE = 'Active', 'Active'
        PENDING_FEE = 'Pending Fee', 'Pending Fee'
        COMPLETED = 'Completed', 'Completed'
        DROPPED = 'Dropped', 'Dropped'
    
    student = models.ForeignKey(
        "accounts.Student", 
        on_delete=models.CASCADE, 
        related_name="enrollments"
    )
    class_section = models.ForeignKey(
        ClassSection, 
        on_delete=models.PROTECT, 
        related_name="enrollments"
    )
    roll_no = models.CharField(max_length=20, null=True, blank=True)
    academic_year = models.ForeignKey(
        AcademicYear,
        on_delete=models.PROTECT,
        related_name="enrollments"
    )
    enrollment_status = models.CharField(
        max_length=50, 
        choices=EnrollmentStatus.choices, 
        default=EnrollmentStatus.ACTIVE
    )

    def clean(self):
        super().clean()
        
        # 1. Profile Status Check: Ensure the student profile is active prior to enrollment validation
        if self.student:
            try:
                validate_active_profile(self.student)
            except ValidationError as e:
                raise ValidationError({'student': e})
        
        if self.student and self.class_section and self.academic_year:
            current_class = self.class_section.class_level
            latest_admission = self.student.admissions.order_by('-admission_date').first()
            
            # --- DYNAMIC CLASS HIERARCHY EVALUATION ---
            # Extracts ordered choice keys to determine numerical class hierarchy ranks.
            class_hierarchy = [choice[0] for choice in current_class.classNameChoices.choices]
            
            def get_class_rank(class_instance):
                """Helper method returning the 0-based hierarchy index for a given class instance."""
                if class_instance and class_instance.class_name in class_hierarchy:
                    return class_hierarchy.index(class_instance.class_name)
                return -1
                
            current_rank = get_class_rank(current_class)

            # ====================================================================
            # RULE 1: NEW ADMISSION / MIGRATION / LEGACY BYPASS CHECKS
            # ====================================================================
            if latest_admission:
                # BYPASS GUARD 1: Migration admissions bypass strict initial class matching
                is_migration = getattr(latest_admission, 'admission_type', '') == 'MIGRATION'
                
                if not is_migration and latest_admission.admission_date:
                    adm_date = latest_admission.admission_date
                    admission_year_str = str(adm_date.year)
                    
                    if hasattr(self.academic_year, 'year_code') and self.academic_year.year_code:
                        # STRICT MATCH: Enforced exclusively for regular admissions occurring in the active academic year
                        if admission_year_str in self.academic_year.year_code:
                            admitted_class = latest_admission.class_level
                            if admitted_class and admitted_class != current_class:
                                raise ValidationError({
                                    'class_section': f"Strict Admission Check: For new regular admissions, the Admitted Class ({admitted_class}) and Selected Class ({current_class}) must match!"
                                })
            else:
                # BYPASS GUARD 2: Legacy students whose original paper admission record is missing in DB
                pass

            # ====================================================================
            # RULE 2: ANTI-DEMOTION CHECKS (Prevents accidental demotion to lower grades)
            # ====================================================================
            
            # Sub-Check A: Prevent enrollment into a grade level lower than the original admission class
            if latest_admission and latest_admission.class_level:
                admitted_rank = get_class_rank(latest_admission.class_level)
                if current_rank < admitted_rank:
                    raise ValidationError({
                        'class_section': f"Demotion Blocked: Student was originally admitted into {latest_admission.class_level}. You cannot enroll them into a lower class ({current_class})."
                    })

            # Sub-Check B: Prevent enrollment into a grade level lower than the previous enrollment record
            last_enrollment = self.student.enrollments.exclude(pk=self.pk).order_by('-academic_year__year_code').first()
            if last_enrollment and last_enrollment.class_section:
                previous_class = last_enrollment.class_section.class_level
                previous_rank = get_class_rank(previous_class)
                
                if current_rank < previous_rank:
                    raise ValidationError({
                        'class_section': f"Demotion Blocked: Student was enrolled in '{previous_class}' in the previous academic session. Demotion to '{current_class}' is not permitted!"
                    })

        # 3. Academic Year Active Status Check
        if self.academic_year and not self.academic_year.is_active:
            raise ValidationError({
                'academic_year': "The selected academic year is not active."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        
    class Meta:
        constraints = [
            # Rule 1: A student can only be enrolled once per academic year.
            models.UniqueConstraint(
                fields=["student", "academic_year"], 
                name="unique_student_academic_year"
            ),
            
            # Rule 2: Duplicate Roll Numbers are not allowed within the same section and academic year.
            models.UniqueConstraint(
                fields=["class_section", "academic_year", "roll_no"], 
                name="unique_roll_no_per_section_year"
            ),
        ]
        
    def __str__(self):
        return f"{self.student} - {self.class_section} ({self.academic_year})"


# =====================================================================
# SECTION C: ACADEMICS & SUBJECT ALLOCATIONS
# Handles assigning subjects to teachers, creating elective study groups, 
# and mapping students to those elective groups.
# =====================================================================

class SubjectAllocation(models.Model):
    """
    Assigns specific subjects to teachers within a particular Class-Section.
    """
    class_section = models.ForeignKey(
        ClassSection, 
        on_delete=models.CASCADE, 
        related_name="subject_allocations"
    )
    subject = models.ForeignKey(
        Subject, 
        on_delete=models.CASCADE, 
        related_name="subject_allocations"
    )
    teacher = models.ForeignKey(
        'accounts.Teacher', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name="subject_allocations"
    )
    
    def clean(self):
        super().clean()
        # Verify that the allocated teacher has an active profile
        validate_active_profile(self.teacher)
        
        # 1. DUPLICATE ALLOCATION CHECK (UI Error Fix)
        # Check if this subject is already allocated in this class section
        duplicate_exists = SubjectAllocation.objects.filter(
            class_section=self.class_section,
            subject=self.subject
        ).exclude(pk=self.pk).exists()
        
        if duplicate_exists:
            raise ValidationError({
                'subject': f"The subject '{self.subject.subject_name}' is already allocated for this class section. Please edit the existing allocation instead."
            })
        
        # 2. STRICT RULE: The designated Class Teacher MUST teach at least one subject in their assigned class.
        if self.class_section and self.class_section.class_teacher:
            class_incharge = self.class_section.class_teacher
            
            # If the admin is assigning this specific subject to a different teacher
            if self.teacher != class_incharge:
                # Check if the Class Teacher has any other subjects assigned in this class.
                teacher_has_other_subjects = SubjectAllocation.objects.filter(
                    class_section=self.class_section,
                    teacher=class_incharge
                ).exclude(pk=self.pk).exists()
                
                # Raise an error if the class teacher is left with zero subjects.
                if not teacher_has_other_subjects:
                    raise ValidationError({
                        'teacher': f"Strict Rule: {class_incharge} is the class in-charge. They must teach at least 1 subject in this class."
                    })
       
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
    
    class Meta:
        constraints = [
            # Ensure the same subject isn't allocated twice in the same class section
            models.UniqueConstraint(fields=["class_section", "subject"], name="unique_class_section_subject")
        ]
        
    def __str__(self):
        return f"{self.subject} in {self.class_section}"


class StudyGroup(models.Model):
    """
    Defines elective subject paths (Study Groups) primarily for 9th and 10th grades (e.g., Computer Science Group, Biology Group).
    """
    group_name = models.CharField(max_length=50)
    class_level = models.ForeignKey(
        Class, 
        on_delete=models.CASCADE, 
        related_name="study_groups"
    )
    subject = models.ForeignKey(
        Subject, 
        on_delete=models.CASCADE, 
        related_name="study_groups"
    )
    teacher = models.ForeignKey(
        'accounts.Teacher', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name="study_groups"
    )
    
    class Meta:
        # Unique Constraint ensures the same group for the same class and subject isn't duplicated.
        constraints = [
            models.UniqueConstraint(
                fields=['class_level', 'subject', 'group_name'], 
                name="unique_study_group_per_class"
            )
        ]

    def clean(self):
        super().clean()
        
        # 1. Profile Validation: Ensure the assigned teacher is active
        validate_active_profile(self.teacher)
        
        # 2. Level Restriction: Study groups are strictly for 9th and 10th grades
        if self.class_level:
            allowed_classes = ['Nine', 'Ten']
            if self.class_level.class_name not in allowed_classes:
                raise ValidationError({
                    'class_level': "Study groups can only be created for 9th and 10th classes."
                })
                
        # 3. Subject Type Restriction: Only Elective subjects can form study groups
        if self.subject and self.subject.subject_type != Subject.SubjectType.ELECTIVE:
            raise ValidationError({
                'subject': "Only an Elective subject can be selected for a study group."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self): 
        return f"{self.group_name} - {self.class_level}"
    

class StudentGroupMap(models.Model):
    """
    Maps an enrolled student to their chosen Elective Study Group.
    Handles conflict resolutions (e.g., preventing a student from taking both Biology and Computer).
    """
    study_group = models.ForeignKey(
        StudyGroup, 
        on_delete=models.CASCADE, 
        related_name="student_maps"
    )
    enrollment = models.ForeignKey(
        Enrollment, 
        on_delete=models.CASCADE, 
        related_name="group_maps"
    )
    
    def clean(self):
        super().clean()
        
        if hasattr(self, 'study_group') and self.study_group and hasattr(self, 'enrollment') and self.enrollment:
            student_class = self.enrollment.class_section.class_level
            group_class = self.study_group.class_level
            
            # 1. Class Match Check: Ensure student class matches the study group class
            if student_class != group_class:
                raise ValidationError({
                    'enrollment': f"The student's class ({student_class}) and the Study Group's class ({group_class}) do not match!"
                })
                
            # 2. Duplicate Subject Check: Prevent student from being added to multiple groups of the same subject
            same_subject_exists = StudentGroupMap.objects.filter(
                enrollment=self.enrollment,
                study_group__subject=self.study_group.subject
            ).exclude(pk=self.pk).exists()
            
            if same_subject_exists:
                raise ValidationError({
                    'enrollment': f"This student is already enrolled in another group for the subject '{self.study_group.subject}'."
                })

            # 3. Mutually Exclusive Logic Check (e.g., Computer vs Biology conflicts)
            current_subject_name = self.study_group.subject.subject_name.lower()
            
            # Use keywords to detect subjects regardless of exact spelling
            is_computer = any(keyword in current_subject_name for keyword in ['computer', 'cs', 'ict'])
            is_biology = any(keyword in current_subject_name for keyword in ['bio', 'biology'])
            
            if is_computer or is_biology:
                # Fetch all other existing group mappings for this student
                other_mappings = StudentGroupMap.objects.filter(
                    enrollment=self.enrollment
                ).exclude(pk=self.pk)
                
                for mapping in other_mappings:
                    existing_sub_name = mapping.study_group.subject.subject_name.lower()
                    
                    existing_is_computer = any(keyword in existing_sub_name for keyword in ['computer', 'cs', 'ict'])
                    existing_is_biology = any(keyword in existing_sub_name for keyword in ['bio', 'biology'])
                    
                    # Conflict Detection: Cannot take Computer if already enrolled in Biology
                    if is_computer and existing_is_biology:
                        raise ValidationError({
                            'enrollment': f"Conflict! This student is already in a Biology group ('{mapping.study_group.subject.subject_name}') and cannot be assigned to Computer."
                        })
                    
                    # Conflict Detection: Cannot take Biology if already enrolled in Computer
                    if is_biology and existing_is_computer:
                        raise ValidationError({
                            'enrollment': f"Conflict! This student is already in a Computer group ('{mapping.study_group.subject.subject_name}') and cannot be assigned to Biology."
                        })
                        
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    class Meta:
        constraints = [
            # Ensure a student cannot be mapped to the exact same study group twice
            models.UniqueConstraint(fields=['study_group', 'enrollment'], name="unique_study_group_enrollment")
        ]

    def __str__(self): 
        return f"{self.enrollment} in {self.study_group}"