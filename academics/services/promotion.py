from collections import defaultdict
from decimal import Decimal
from typing import Any, Dict, List, Tuple

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum

from academics.models import (
    AcademicYear,
    Class,
    ClassSection,
    Enrollment,
    SubjectAllocation,
)
from accounts.models import Student
from exams.models import ExamResult, ExamTerm


class PromotionService:
    """
    Comprehensive Promotion Service executing academic advancement logic
    from Nursery through Grade 10 in accordance with official requirements.
    """

    # ================================================================
    # SECTION 1: CONSTANTS & CONFIGURATION
    # ================================================================

    PASS_PERCENT = Decimal("0.33")
    MAX_SUPPLY_SUBJECTS = 2
    MAX_ALLOWED_MISSED_SUBJECTS = 3  # Auto-repeat threshold if exceeded

    CLASS_ORDER = [
        "Nursery",
        "Prep",
        "One",
        "Two",
        "Three",
        "Four",
        "Five",
        "Six",
        "Seven",
        "Eight",
        "Nine",
        "Ten",
    ]

    SCHOOL_RESULT_CLASSES = {
        "Nursery",
        "Prep",
        "One",
        "Two",
        "Three",
        "Four",
        "Five",
        "Six",
        "Seven",
        "Eight",
    }

    BOARD_CLASSES = {
        "Nine",
        "Ten",
    }

    # ================================================================
    # SECTION 2: MAIN PROMOTION ENTRY POINT
    # ================================================================

    @classmethod
    @transaction.atomic
    def promote_students(cls) -> Dict[str, Any]:
        """
        Executes the main promotion workflow atomically across all classes:
        1. Retrieves and validates the currently active Academic Year.
        2. Resolves or initializes the next Academic Year.
        3. Prevents duplicate promotion runs for the target Academic Year.
        4. Fetches active student enrollments for processing.
        5. Evaluates exam results for internal school classes (Nursery - Grade 8).
        6. Allocates sections and roll numbers based on merit and repeater policies.
        7. Transitions Grade 9 students directly to Grade 10.
        8. Graduates Grade 10 students out of the school system.
        9. Performs batch updates/creations in the database.
        10. Switches system activation to the new Academic Year.
        """

        # Step 1: Fetch and validate the current active academic year
        current_year = cls._get_active_academic_year()

        # Step 2: Retrieve or create the target next academic year
        next_year = cls._get_next_academic_year(current_year)

        # Step 3: Ensure promotion hasn't already been executed for the target year
        cls._validate_duplicate_promotion(next_year)

        # Step 4: Fetch active enrollments in the current academic year
        active_enrollments = cls._get_active_enrollments(current_year)

        # If no active students exist, activate the next year and exit early
        if not active_enrollments:
            cls._switch_academic_year(current_year, next_year)
            return {
                "academic_year": current_year.year_code,
                "next_academic_year": next_year.year_code,
                "promoted": 0,
                "supply": 0,
                "repeated": 0,
                "graduated": 0,
            }

        # Step 5: Prefetch structural mappings for classes and sections
        classes_map = cls._get_all_classes_map()
        sections_by_class = cls._get_sections_by_class_map()

        # Group current active enrollments by class name for class-level processing
        enrollments_by_class = defaultdict(list)
        for enrollment in active_enrollments:
            c_name = enrollment.class_section.class_level.class_name
            enrollments_by_class[c_name].append(enrollment)

        # Step 6: Evaluate school-based examination results (Nursery to Grade 8)
        school_result_enrollments = [
            e for e in active_enrollments
            if e.class_section.class_level.class_name in cls.SCHOOL_RESULT_CLASSES
        ]

        result_map = {}
        if school_result_enrollments:
            final_term = cls._get_final_term(current_year)
            result_map = cls._build_result_map(school_result_enrollments, final_term)

        # Containers for batch database operations
        new_enrollments: List[Enrollment] = []
        enrollments_to_complete: List[Enrollment] = []
        students_to_graduate: List[Student] = []

        summary = {
            "academic_year": current_year.year_code,
            "next_academic_year": next_year.year_code,
            "promoted": 0,
            "supply": 0,
            "repeated": 0,
            "graduated": 0,
        }

        # Tracks evaluated students grouped by their target class
        promoted_incoming_by_class = defaultdict(list)
        repeaters_by_class = defaultdict(list)

        # Step 7: Iterate through each class in sequence and evaluate promotions
        for class_name in cls.CLASS_ORDER:
            current_students = enrollments_by_class.get(class_name, [])
            if not current_students:
                continue

            # Case A: Grade 10 students graduate from school
            if class_name == "Ten":
                cls._process_ten_graduation(
                    current_students,
                    enrollments_to_complete,
                    students_to_graduate,
                    summary,
                )
                continue

            # Case B: Grade 9 students transition directly to Grade 10
            if class_name == "Nine":
                cls._process_nine_transition(
                    current_students,
                    classes_map,
                    sections_by_class,
                    next_year,
                    new_enrollments,
                    enrollments_to_complete,
                    summary,
                )
                continue

            # Case C: Nursery to Grade 8 performance-based evaluation
            for enrollment in current_students:
                res = result_map.get(enrollment.id)
                evaluated_item = cls._evaluate_student_performance(enrollment, res)

                if evaluated_item["status"] in {"PROMOTED", "SUPPLY"}:
                    target_class_name = cls._get_next_class(class_name)
                    promoted_incoming_by_class[target_class_name].append(evaluated_item)
                else:
                    repeaters_by_class[class_name].append(evaluated_item)

        # Step 8: Allocate sections and roll numbers for internal classes
        for class_name in cls.CLASS_ORDER:
            if class_name in cls.BOARD_CLASSES:
                continue

            target_class_obj = classes_map.get(class_name)
            if not target_class_obj:
                continue

            target_sections = sections_by_class.get(target_class_obj.id, [])
            if not target_sections:
                # Raise error if students exist for target class but no sections exist
                if promoted_incoming_by_class[class_name] or repeaters_by_class[class_name]:
                    raise ValidationError(
                        f"No sections available for Class '{class_name}'."
                    )
                continue

            incoming_promoted = promoted_incoming_by_class.get(class_name, [])
            staying_repeaters = repeaters_by_class.get(class_name, [])

            if not incoming_promoted and not staying_repeaters:
                continue

            allocations = cls._allocate_sections_for_class(
                promoted_students=incoming_promoted,
                repeater_students=staying_repeaters,
                sections=target_sections,
            )

            for alloc in allocations:
                new_enrollments.append(
                    Enrollment(
                        student=alloc["student"],
                        class_section=alloc["class_section"],
                        roll_no=alloc["roll_no"],
                        academic_year=next_year,
                        enrollment_status=Enrollment.EnrollmentStatus.PENDING_FEE,
                    )
                )

                prev_enrollment = alloc["previous_enrollment"]
                prev_enrollment.enrollment_status = Enrollment.EnrollmentStatus.COMPLETED
                enrollments_to_complete.append(prev_enrollment)

                if alloc["status"] == "PROMOTED":
                    summary["promoted"] += 1
                elif alloc["status"] == "SUPPLY":
                    summary["supply"] += 1
                elif alloc["status"] == "REPEAT":
                    summary["repeated"] += 1

        # Step 9: Batch database operations
        if enrollments_to_complete:
            Enrollment.objects.bulk_update(
                enrollments_to_complete,
                ["enrollment_status"],
                batch_size=1000,
            )

        if new_enrollments:
            Enrollment.objects.bulk_create(
                new_enrollments,
                batch_size=1000,
            )

        if students_to_graduate:
            Student.objects.bulk_update(
                students_to_graduate,
                ["registration_status"],
                batch_size=1000,
            )

        # Step 10: Deactivate current academic year and activate the next
        cls._switch_academic_year(current_year, next_year)

        return summary

    # ================================================================
    # SECTION 3: PERFORMANCE EVALUATION LOGIC (Nursery - Grade 8)
    # ================================================================

    @classmethod
    def _evaluate_student_performance(
        cls,
        enrollment: Enrollment,
        result_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Evaluates individual student performance against pass criteria:
        - Missing result or 0 exam records -> REPEAT.
        - Missed / Absent subjects > 3 -> REPEAT (Excessive absence rule).
        - Failed subjects <= 2 -> PROMOTED / SUPPLY (Promote to next class).
        - Failed subjects >= 3 -> REPEAT (Retain in current class).
        """
        if not result_data:
            return {
                "enrollment": enrollment,
                "failed_count": None,
                "total_obtained": Decimal("0"),
                "percentage": Decimal("0"),
                "status": "REPEAT",
                "reason": "NO_EXAM_RECORD",
            }

        failed_count = result_data["failed_count"]
        absent_count = result_data["absent_count"]
        missing_count = len(result_data["missing_subject_ids"])
        total_obtained = result_data["total_obtained"]
        percentage = result_data["percentage"]

        total_missed = absent_count + missing_count

        # Excessive absences/missed exams result in automatic failure
        if total_missed > cls.MAX_ALLOWED_MISSED_SUBJECTS:
            return {
                "enrollment": enrollment,
                "failed_count": failed_count + total_missed,
                "total_obtained": total_obtained,
                "percentage": percentage,
                "status": "REPEAT",
                "reason": "MISSED_MORE_THAN_3_EXAMS",
            }

        # Add missed subjects (<= 3) to failed subject tally
        effective_failed_count = failed_count + total_missed

        if effective_failed_count == 0:
            status = "PROMOTED"
        elif effective_failed_count <= cls.MAX_SUPPLY_SUBJECTS:
            status = "SUPPLY"
        else:
            status = "REPEAT"

        return {
            "enrollment": enrollment,
            "failed_count": effective_failed_count,
            "total_obtained": total_obtained,
            "percentage": percentage,
            "status": status,
            "reason": None,
        }

    # ================================================================
    # SECTION 4: RESULT MAP BUILDER
    # ================================================================

    @classmethod
    def _build_result_map(
        cls,
        enrollments: List[Enrollment],
        final_term: ExamTerm,
    ) -> Dict[int, Dict[str, Any]]:
        """
        Fetches and aggregates examination marks exclusively for the Final Term.
        First and second term scores are ignored per evaluation guidelines.
        """
        if not enrollments:
            return {}

        enrollment_ids = [e.id for e in enrollments]
        class_section_ids = {e.class_section_id for e in enrollments}

        # Fetch expected subject allocations for each section
        alloc_rows = SubjectAllocation.objects.filter(
            class_section_id__in=class_section_ids
        ).values("class_section_id", "subject_id")

        expected_subjects_map = defaultdict(set)
        for row in alloc_rows:
            expected_subjects_map[row["class_section_id"]].add(row["subject_id"])

        # Ensure all class sections have configured subject allocations
        for e in enrollments:
            if not expected_subjects_map.get(e.class_section_id):
                raise ValidationError(
                    f"Subject allocation is missing for Class Section '{e.class_section}'."
                )

        # Retrieve aggregate exam results for the Final Term
        result_rows = (
            ExamResult.objects.filter(
                term=final_term,
                enrollment_id__in=enrollment_ids,
            )
            .values("enrollment_id", "subject_id", "result_status")
            .annotate(
                obtained_marks=Sum("obtained_marks"),
                total_marks=Sum("total_marks"),
            )
        )

        results_by_enrollment = defaultdict(dict)
        for row in result_rows:
            results_by_enrollment[row["enrollment_id"]][row["subject_id"]] = row

        result_map = {}

        for e in enrollments:
            student_results = results_by_enrollment.get(e.id, {})
            expected_subjects = expected_subjects_map[e.class_section_id]

            if not student_results:
                continue

            total_obtained = Decimal("0")
            total_marks = Decimal("0")
            failed_count = 0
            absent_count = 0

            missing_subject_ids = expected_subjects - set(student_results.keys())

            for sub_id in expected_subjects:
                row = student_results.get(sub_id)
                if not row:
                    continue

                obtained = row["obtained_marks"] or Decimal("0")
                total = row["total_marks"] or Decimal("0")

                total_obtained += obtained
                total_marks += total

                # Count absent records
                if row["result_status"] == ExamResult.ResultStatus.ABSENT:
                    absent_count += 1
                    continue

                # Check pass threshold (< 33%)
                pass_threshold = total * cls.PASS_PERCENT
                if obtained < pass_threshold:
                    failed_count += 1

            percentage = (
                (total_obtained / total_marks * Decimal("100"))
                if total_marks > 0
                else Decimal("0")
            )

            result_map[e.id] = {
                "total_obtained": total_obtained,
                "total_marks": total_marks,
                "failed_count": failed_count,
                "absent_count": absent_count,
                "percentage": percentage,
                "missing_subject_ids": missing_subject_ids,
                "is_complete": len(missing_subject_ids) == 0,
            }

        return result_map

    # ================================================================
    # SECTION 5: SECTION & ROLL NO ALLOCATION ENGINE
    # ================================================================

    @classmethod
    def _allocate_sections_for_class(
        cls,
        promoted_students: List[Dict[str, Any]],
        repeater_students: List[Dict[str, Any]],
        sections: List[ClassSection],
    ) -> List[Dict[str, Any]]:
        """
        Allocates sections and assigns roll numbers based on promotion rules:
        1. Promoted students: Distributed evenly across sections (A, B, C...)
           in descending merit order (obtained marks). Roll numbers start at 1.
        2. Repeaters: Assigned strictly to the LAST SECTION of the class.
           Roll numbers continue sequentially following the promoted students in that section.
        """
        allocations = []
        num_sections = len(sections)

        if not sections:
            raise ValidationError("No sections available for section allocation.")

        # ------------------------------------------------------------
        # Step A: Sort Promoted Students by Merit
        # ------------------------------------------------------------
        promoted_students.sort(
            key=lambda item: (
                -item["total_obtained"],
                cls._registration_sort_value(
                    item["enrollment"].student.registration_no
                ),
            )
        )

        # ------------------------------------------------------------
        # Step B: Distribute Promoted Students evenly across sections
        # ------------------------------------------------------------
        p_count = len(promoted_students)
        base_size = p_count // num_sections
        extra = p_count % num_sections

        current_p_idx = 0
        section_student_counts = {}

        for sec_idx, section in enumerate(sections):
            sec_capacity = base_size + (1 if sec_idx < extra else 0)
            sec_promoted = promoted_students[current_p_idx : current_p_idx + sec_capacity]

            for roll_idx, item in enumerate(sec_promoted, start=1):
                allocations.append(
                    {
                        "student": item["enrollment"].student,
                        "previous_enrollment": item["enrollment"],
                        "class_section": section,
                        "roll_no": str(roll_idx),
                        "status": item["status"],
                    }
                )

            section_student_counts[section.id] = len(sec_promoted)
            current_p_idx += sec_capacity

        # ------------------------------------------------------------
        # Step C: Allocate Repeaters to the LAST SECTION
        # ------------------------------------------------------------
        if repeater_students:
            last_section = sections[-1]
            last_sec_promoted_count = section_student_counts.get(last_section.id, 0)

            # Sort repeaters internally by marks
            repeater_students.sort(
                key=lambda item: (
                    -item["total_obtained"],
                    cls._registration_sort_value(
                        item["enrollment"].student.registration_no
                    ),
                )
            )

            # Roll number sequence starts directly after promoted students in the last section
            starting_roll_no = last_sec_promoted_count + 1

            for offset, item in enumerate(repeater_students):
                assigned_roll = starting_roll_no + offset
                allocations.append(
                    {
                        "student": item["enrollment"].student,
                        "previous_enrollment": item["enrollment"],
                        "class_section": last_section,
                        "roll_no": str(assigned_roll),
                        "status": "REPEAT",
                    }
                )

        return allocations

    # ================================================================
    # SECTION 6: BOARD CLASS TRANSITIONS (Grades 9 & 10)
    # ================================================================

    @classmethod
    def _process_nine_transition(
        cls,
        nine_enrollments: List[Enrollment],
        classes_map: Dict[str, Class],
        sections_by_class: Dict[int, List[ClassSection]],
        next_year: AcademicYear,
        new_enrollments: List[Enrollment],
        enrollments_to_complete: List[Enrollment],
        summary: Dict[str, int],
    ) -> None:
        """
        Direct transition for Grade 9 to Grade 10:
        - Does not await board examination results.
        - Preserves existing section assignments (e.g., 9-A -> 10-A) and roll numbers.
        """
        target_class = classes_map.get("Ten")
        if not target_class:
            raise ValidationError("Class 'Ten' was not found in the system.")

        target_sections = sections_by_class.get(target_class.id, [])
        if not target_sections:
            raise ValidationError("No sections are available for Class Ten.")

        # Map Grade 10 sections by underlying section identity (9-A -> 10-A mapping)
        target_section_map = {sec.section_id: sec for sec in target_sections}

        for enrollment in nine_enrollments:
            old_sec_id = enrollment.class_section.section_id
            target_section = target_section_map.get(old_sec_id)

            if not target_section:
                sec_name = enrollment.class_section.section.section_name
                raise ValidationError(
                    f"Student '{enrollment.student}' is currently in Grade 9 Section {sec_name}, "
                    f"but no matching section exists in Class Ten."
                )

            new_enrollments.append(
                Enrollment(
                    student=enrollment.student,
                    class_section=target_section,
                    roll_no=enrollment.roll_no,  # Retain identical Roll Number
                    academic_year=next_year,
                    enrollment_status=Enrollment.EnrollmentStatus.PENDING_FEE,
                )
            )

            enrollment.enrollment_status = Enrollment.EnrollmentStatus.COMPLETED
            enrollments_to_complete.append(enrollment)
            summary["promoted"] += 1

    @classmethod
    def _process_ten_graduation(
        cls,
        ten_enrollments: List[Enrollment],
        enrollments_to_complete: List[Enrollment],
        students_to_graduate: List[Student],
        summary: Dict[str, int],
    ) -> None:
        """
        Graduation process for Grade 10 students:
        - Marks enrollment as COMPLETED and student status as GRADUATED.
        - No new enrollment record is created.
        """
        for enrollment in ten_enrollments:
            enrollment.enrollment_status = Enrollment.EnrollmentStatus.COMPLETED
            enrollments_to_complete.append(enrollment)

            student = enrollment.student
            student.registration_status = Student.RegistrationStatus.GRADUATED
            students_to_graduate.append(student)

            summary["graduated"] += 1

    # ================================================================
    # SECTION 7: HELPER UTILITIES & VALIDATIONS
    # ================================================================

    @classmethod
    def _get_active_academic_year(cls) -> AcademicYear:
        """Retrieves and locks the currently active academic year."""
        try:
            return AcademicYear.objects.select_for_update().get(is_active=True)
        except AcademicYear.DoesNotExist:
            raise ValidationError("No active Academic Year exists in the system.")
        except AcademicYear.MultipleObjectsReturned:
            raise ValidationError("Multiple active Academic Years detected in the system.")

    @classmethod
    def _get_next_academic_year(cls, current_year: AcademicYear) -> AcademicYear:
        """Calculates and gets or creates the subsequent academic year instance."""
        try:
            start_year, end_year = map(int, current_year.year_code.split("-"))
        except (ValueError, AttributeError):
            raise ValidationError(f"Invalid Academic Year Format: {current_year.year_code}")

        next_year_code = f"{start_year + 1}-{end_year + 1}"
        next_year, _ = AcademicYear.objects.get_or_create(
            year_code=next_year_code,
            defaults={"is_active": False},
        )
        return next_year

    @classmethod
    def _validate_duplicate_promotion(cls, next_year: AcademicYear) -> None:
        """Ensures promotion cannot be executed twice for the same target year."""
        if Enrollment.objects.filter(academic_year=next_year).exists():
            raise ValidationError(
                f"Enrollments already exist for Academic Year {next_year.year_code}. "
                "Promotion cannot be executed again."
            )

    @classmethod
    def _get_active_enrollments(cls, current_year: AcademicYear) -> List[Enrollment]:
        """Fetches active enrollments along with related foreign key relationships."""
        return list(
            Enrollment.objects.select_for_update()
            .select_related(
                "student",
                "class_section",
                "class_section__class_level",
                "class_section__section",
            )
            .filter(
                academic_year=current_year,
                enrollment_status=Enrollment.EnrollmentStatus.ACTIVE,
            )
        )

    @classmethod
    def _get_all_classes_map(cls) -> Dict[str, Class]:
        """Fetches all Class instances mapped by class_name."""
        classes = {c.class_name: c for c in Class.objects.all()}
        cls._validate_required_classes(classes)
        return classes

    @classmethod
    def _validate_required_classes(cls, classes_map: Dict[str, Class]) -> None:
        """Validates that all configured CLASS_ORDER levels exist in the database."""
        missing = [c for c in cls.CLASS_ORDER if c not in classes_map]
        if missing:
            raise ValidationError(f"Required Classes missing in the system: {', '.join(missing)}")

    @classmethod
    def _get_sections_by_class_map(cls) -> Dict[int, List[ClassSection]]:
        """Maps ClassSection instances grouped by class_level_id."""
        class_sections = ClassSection.objects.select_related(
            "section", "class_level"
        ).order_by("class_level_id", "section__section_name")

        result = defaultdict(list)
        for cs in class_sections:
            result[cs.class_level_id].append(cs)
        return result

    @classmethod
    def _get_final_term(cls, academic_year: AcademicYear) -> ExamTerm:
        """Retrieves the Final Term object for the given academic year."""
        try:
            return ExamTerm.objects.get(
                academic_year=academic_year,
                term_name=ExamTerm.TermType.FINAL_TERM,
            )
        except ExamTerm.DoesNotExist:
            raise ValidationError(f"Final Term not found for Academic Year {academic_year.year_code}.")
        except ExamTerm.MultipleObjectsReturned:
            raise ValidationError(f"Multiple Final Terms found for Academic Year {academic_year.year_code}.")

    @classmethod
    def _get_next_class(cls, current_class_name: str) -> str:
        """Resolves the subsequent class name based on CLASS_ORDER."""
        try:
            idx = cls.CLASS_ORDER.index(current_class_name)
        except ValueError:
            raise ValidationError(f"Unknown class name: {current_class_name}")

        if idx >= len(cls.CLASS_ORDER) - 1:
            raise ValidationError(f"No subsequent class exists after '{current_class_name}'.")

        return cls.CLASS_ORDER[idx + 1]

    @staticmethod
    def _registration_sort_value(registration_no: Any) -> Tuple[int, Any]:
        """Alpha-numeric tie-breaker sorting utility for student registration numbers."""
        if registration_no is None:
            return (1, "")
        val = str(registration_no).strip()
        if not val:
            return (1, "")
        if val.isdigit():
            return (0, int(val))
        return (1, val.lower())

    @staticmethod
    def _switch_academic_year(current_year: AcademicYear, next_year: AcademicYear) -> None:
        """
        Deactivates the current academic year and activates the next academic year.
        Uses .update() instead of .save() to bypass custom model clean() validation.
        """
        AcademicYear.objects.filter(pk=current_year.pk).update(is_active=False)
        AcademicYear.objects.filter(pk=next_year.pk).update(is_active=True)