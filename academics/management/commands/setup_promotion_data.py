import random
from decimal import Decimal
from datetime import date
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User, Student, Teacher, Role, Gender
from academics.models import (
    AcademicYear, Class, Section, ClassSection, 
    Subject, SubjectAllocation, Enrollment
)
from exams.models import ExamTerm, ExamResult

class Command(BaseCommand):
    help = 'Generates dummy data to test the student promotion logic according to school requirements'

    @transaction.atomic
    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.WARNING("Wiping old test data (Students, Exams, Enrollments)..."))
        
        # Safely delete old data to avoid UniqueConstraint / Foreign Key errors
        ExamResult.objects.all().delete()
        ExamTerm.objects.all().delete()
        Enrollment.objects.all().delete()
        SubjectAllocation.objects.all().delete()
        ClassSection.objects.all().delete()
        Subject.objects.all().delete()
        Section.objects.all().delete()
        Class.objects.all().delete()
        AcademicYear.objects.all().delete()
        Student.objects.all().delete()
        Teacher.objects.all().delete()
        User.objects.exclude(is_superuser=True).delete()

        self.stdout.write(self.style.SUCCESS("Old data cleared. Generating new testing data..."))

        # 1. ACADEMIC YEARS (Current Active + Next Year for Promotion)
        current_year = AcademicYear.objects.create(year_code="2023-2024", is_active=True)
        next_year = AcademicYear.objects.create(year_code="2024-2025", is_active=False)
        
        self.stdout.write("- Created Academic Years: 2023-2024 (Active) & 2024-2025 (Inactive)")

        # 2. SECTIONS
        section_a = Section.objects.create(section_name="A")
        section_b = Section.objects.create(section_name="B") # Repeaters / Last section

        # 3. CLASSES, UNIQUE TEACHERS & CLASS SECTIONS (Fixing the Class Teacher constraint error)
        class_names = ['Eight', 'Nine', 'Ten'] 
        subjects_data = ["Mathematics", "English", "Science"]

        for idx, c_name in enumerate(class_names):
            # Create a unique teacher for each class to avoid unique constraint violations on class_teacher
            t_user = User.objects.create(email=f"teacher_{c_name.lower()}@school.com", role=Role.TEACHER)
            teacher = Teacher.objects.create(
                user=t_user, first_name=f"Teacher_{c_name}", last_name="Khan", 
                phone=f"030012345{idx}7", cnic=f"12345-123456{idx}-1", gender=Gender.MALE
            )

            cls_obj = Class.objects.create(class_name=c_name)
            
            # Section A gets the class teacher
            cs_a = ClassSection.objects.create(class_level=cls_obj, section=section_a, class_teacher=teacher)
            # Section B doesn't require a class teacher in this context
            cs_b = ClassSection.objects.create(class_level=cls_obj, section=section_b)

            # Create subjects and allocate them so the class teacher teaches at least one subject
            for sub_name in subjects_data:
                sub, _ = Subject.objects.get_or_create(subject_name=sub_name)
                SubjectAllocation.objects.create(class_section=cs_a, subject=sub, teacher=teacher)
                SubjectAllocation.objects.create(class_section=cs_b, subject=sub, teacher=teacher)

        self.stdout.write("- Created Classes, Unique Teachers, Sections, Subjects & Allocations successfully")

        # 4. EXAM TERM (FINAL TERM - Required for 8th promotion logic)
        final_term = ExamTerm.objects.create(
            term_name=ExamTerm.TermType.FINAL_TERM, 
            academic_year=current_year
        )

        # Helper function for student creation (uses Registration Number based email format as per requirements)
        def create_student(first_name, reg_no, class_name_str):
            s_email = f"std.{reg_no.lower()}@school.com"
            s_user = User.objects.create(email=s_email, role=Role.STUDENT)
            student = Student.objects.create(
                user=s_user, first_name=first_name, last_name="Test", father_name="Father Test",
                date_of_birth=date(2010, 1, 1), emergency_phone="03000000000",
                b_form_no=f"12345-{random.randint(1000000, 9999999)}-1",
                registration_no=reg_no, registration_status=Student.RegistrationStatus.ACTIVE
            )
            target_class = Class.objects.get(class_name=class_name_str)
            target_cs = ClassSection.objects.get(class_level=target_class, section=section_a)
            
            enrollment = Enrollment.objects.create(
                student=student, class_section=target_cs, 
                academic_year=current_year, roll_no=reg_no,
                enrollment_status=Enrollment.EnrollmentStatus.ACTIVE
            )
            return enrollment

        # 5. STUDENTS, ENROLLMENTS & RESULTS SCENARIOS
        subjects = Subject.objects.all()

        # Scenario 1: Class 8 - All Pass (0 Fail) -> Should promote to 9th
        e_pass = create_student("Passer", "1001", "Eight")
        for sub in subjects:
            ExamResult.objects.create(
                term=final_term, enrollment=e_pass, subject=sub,
                obtained_marks=Decimal("75"), total_marks=Decimal("100"), grade="B"
            )

        # Scenario 2: Class 8 - Supply (1 Fail subject) -> Should pass & promote to 9th
        e_supply = create_student("SupplyStudent", "1002", "Eight")
        for idx, sub in enumerate(subjects):
            marks = Decimal("30") if idx == 0 else Decimal("70")
            ExamResult.objects.create(
                term=final_term, enrollment=e_supply, subject=sub,
                obtained_marks=marks, total_marks=Decimal("100"), grade="F" if idx == 0 else "C"
            )

        # Scenario 3: Class 8 - Repeat (All Fail / 3 Subjects Fail) -> Should fail & stay in 8th (Section B)
        e_fail = create_student("Repeater", "1003", "Eight")
        for sub in subjects:
            ExamResult.objects.create(
                term=final_term, enrollment=e_fail, subject=sub,
                obtained_marks=Decimal("20"), total_marks=Decimal("100"), grade="F"
            )

        # Scenario 4: Class 8 - Absent / No Exam Given -> Should auto-fail and stay in 8th
        e_absent = create_student("Absentee", "1004", "Eight")
        # No exam results created to simulate missing exams completely

        # Scenario 5: Class 9 - Direct Transition -> Should move to 10th with same section/roll no
        e_nine = create_student("Niner", "2001", "Nine")

        # Scenario 6: Class 10 - Graduation -> Should mark as Graduated / Out of system
        e_ten = create_student("TenthGrad", "3001", "Ten")

        self.stdout.write(self.style.SUCCESS("""
        =========================================================
        MUKAMMAL DUMMY DATA GENERATED SUCCESSFULLY WITHOUT ERRORS!
        =========================================================
        - Passer (1001): Class 8 (All Pass -> Promote)
        - SupplyStudent (1002): Class 8 (1 Fail -> Promote with Supply)
        - Repeater (1003): Class 8 (All Fail -> Repeat in Section B)
        - Absentee (1004): Class 8 (No Exams -> Auto Fail & Repeat)
        - Niner (2001): Class 9 (Direct Transition to Class 10)
        - TenthGrad (3001): Class 10 (Will Graduate / Out)
        =========================================================
        """))