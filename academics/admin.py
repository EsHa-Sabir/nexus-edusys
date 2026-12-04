from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from .models import (
    AcademicYear,
    Class,
    Section,
    Subject,
    ClassSection,
    Enrollment,
    SubjectAllocation,
    StudyGroup,
    StudentGroupMap,
)

from .services.promotion import PromotionService


# =====================================================================
# 1. INLINES
# =====================================================================

class ClassSectionInline(admin.TabularInline):
    model = ClassSection
    extra = 1
    fields = ("section", "class_teacher")
    verbose_name_plural = "Class Sections & Class Teachers"
    show_change_link = True


class SubjectAllocationInline(admin.TabularInline):
    model = SubjectAllocation
    extra = 1
    fields = ("subject", "teacher")
    verbose_name_plural = "Subjects Assigned to this Class"


class EnrollmentInline(admin.TabularInline):
    model = Enrollment
    extra = 0
    fields = (
        "student",
        "roll_no",
        "academic_year",
        "enrollment_status",
    )
    verbose_name_plural = "Enrolled Students"


class StudentGroupMapInline(admin.TabularInline):
    model = StudentGroupMap
    extra = 1
    verbose_name_plural = "Students in this Study Group"


# =====================================================================
# 2. ACADEMIC YEAR ADMIN
# =====================================================================

@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):

    list_display = (
        "year_code",
        "is_active",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "year_code",
    )

    ordering = (
        "-year_code",
    )

    actions = [
        "run_promotion",
    ]

    # ================================================================
    # PROMOTION ACTION
    # ================================================================

    @admin.action(
        description="Promote Students to Next Academic Year"
    )
    def run_promotion(self, request, queryset):

        # ------------------------------------------------------------
        # Sirf ACTIVE Academic Year select hona chahiye.
        # ------------------------------------------------------------

        active_years = queryset.filter(
            is_active=True
        )

        if active_years.count() != 1:

            self.message_user(
                request,
                (
                    "Please sirf ACTIVE Academic Year select karein. "
                    "Promotion ek waqt mein sirf active Academic Year "
                    "se run ki ja sakti hai."
                ),
                level=messages.ERROR,
            )

            return

        # ------------------------------------------------------------
        # Promotion Service
        #
        # Important:
        #
        # 1. Nursery -> 8th
        #    Final school result based promotion
        #
        # 2. 9th -> 10th
        #    NO final result required
        #    Same section
        #    Same roll number
        #
        # 3. 10th -> Graduate
        #    NO final result required
        #
        # Yeh sari business logic PromotionService ke andar hai.
        # ------------------------------------------------------------

        try:

            result = PromotionService.promote_students()

        except ValidationError as exc:

            # Django ValidationError ko readable banana
            if hasattr(exc, "message_dict"):

                error_messages = []

                for field, errors in exc.message_dict.items():

                    if isinstance(errors, (list, tuple)):

                        for error in errors:
                            error_messages.append(
                                f"{field}: {error}"
                            )

                    else:
                        error_messages.append(
                            f"{field}: {errors}"
                        )

                message = " | ".join(
                    error_messages
                )

            else:

                message = str(exc)

            self.message_user(
                request,
                f"Promotion failed: {message}",
                level=messages.ERROR,
            )

            return

        except Exception as exc:

            self.message_user(
                request,
                (
                    "Promotion failed due to an unexpected error: "
                    f"{str(exc)}"
                ),
                level=messages.ERROR,
            )

            return

        # ------------------------------------------------------------
        # SUCCESS MESSAGE
        # ------------------------------------------------------------

        self.message_user(
            request,
            (
                "Promotion successfully complete. "
                f"{result['promoted']} promoted, "
                f"{result['supply']} supply, "
                f"{result['repeated']} repeated, "
                f"{result['graduated']} graduated. "
                f"New Academic Year: "
                f"{result['next_academic_year']}"
            ),
            level=messages.SUCCESS,
        )


# =====================================================================
# 3. CLASS ADMIN
# =====================================================================

@admin.register(Class)
class ClassAdmin(admin.ModelAdmin):

    list_display = (
        "class_name",
    )

    search_fields = (
        "class_name",
    )

    inlines = [
        ClassSectionInline,
    ]


# =====================================================================
# 4. SECTION ADMIN
# =====================================================================

@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):

    list_display = (
        "section_name",
    )

    search_fields = (
        "section_name",
    )


# =====================================================================
# 5. SUBJECT ADMIN
# =====================================================================

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):

    list_display = (
        "subject_name",
        "subject_type",
    )

    list_filter = (
        "subject_type",
    )

    search_fields = (
        "subject_name",
    )


# =====================================================================
# 6. CLASS SECTION ADMIN
# =====================================================================

@admin.register(ClassSection)
class ClassSectionAdmin(admin.ModelAdmin):

    list_display = (
        "class_level",
        "section",
        "class_teacher",
    )

    list_filter = (
        "class_level",
        "section",
    )

    search_fields = (
        "class_teacher__first_name",
    )

    inlines = [
        SubjectAllocationInline,
        EnrollmentInline,
    ]


# =====================================================================
# 7. ENROLLMENT ADMIN
# =====================================================================

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):

    list_display = (
        "student",
        "class_section",
        "roll_no",
        "academic_year",
        "enrollment_status",
    )

    list_filter = (
        "academic_year",
        "enrollment_status",
        "class_section__class_level",
    )

    search_fields = (
        "student__first_name",
        "roll_no",
    )


# =====================================================================
# 8. SUBJECT ALLOCATION ADMIN
# =====================================================================

@admin.register(SubjectAllocation)
class SubjectAllocationAdmin(admin.ModelAdmin):

    list_display = (
        "subject",
        "class_section",
        "teacher",
    )

    list_filter = (
        "subject",
        "class_section__class_level",
    )

    search_fields = (
        "teacher__first_name",
    )


# =====================================================================
# 9. STUDY GROUP ADMIN
# =====================================================================

@admin.register(StudyGroup)
class StudyGroupAdmin(admin.ModelAdmin):

    list_display = (
        "group_name",
        "class_level",
        "subject",
        "teacher",
    )

    list_filter = (
        "class_level",
    )

    inlines = [
        StudentGroupMapInline,
    ]


# =====================================================================
# 10. STUDENT GROUP MAP ADMIN
# =====================================================================

@admin.register(StudentGroupMap)
class StudentGroupMapAdmin(admin.ModelAdmin):

    list_display = (
        "enrollment",
        "study_group",
    )

    list_filter = (
        "study_group__group_name",
    )