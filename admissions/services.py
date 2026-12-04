from django.db import transaction
from django.utils import timezone

from accounts.models import Student
from accounts.services import update_profile_status
from .models import AdmissionRecord


# ==============================================================================
# 1. ADMISSION SERVICE LOGIC
# ==============================================================================

def create_admission(student, class_level, admission_date, admission_fee, admission_type, remarks=""):
    """
    Creates a new student admission record and securely generates 
    a unique sequential admission number in the ADM-YYYY-XXXX format.
    """
    # Determine the academic year based on the provided admission date, or fallback to the current system year
    current_year = admission_date.year if admission_date else timezone.now().year

    # ATOMIC TRANSACTION: Ensures complete data integrity. If any error occurs inside 
    # this block, all database changes are rolled back automatically.
    with transaction.atomic():
        
        # Automatically update the student status to active if it's a re-admission 
        # or if the student's registration status was previously marked as left
        if admission_type == AdmissionRecord.AdmissionType.RE_ADMISSION or student.registration_status == Student.RegistrationStatus.LEFT:
            update_profile_status(student, Student.RegistrationStatus.ACTIVE)
            
        # 1. SELECT FOR UPDATE: Retrieve the latest admission record for the current year 
        # and lock the table row to prevent race conditions and duplicate numbers during concurrent requests
        last_record = AdmissionRecord.objects.select_for_update().filter(
            admission_date__year=current_year
        ).order_by('-id').first()

        # 2. Extract and compute the next incremented sequence number
        if last_record and last_record.admission_no:
            # Extract the numeric string component from the previous admission number (e.g., '0045' from 'ADM-2026-0045') and convert to an integer
            last_sequence = int(last_record.admission_no.split('-')[-1])
            new_sequence = last_sequence + 1
        else:
            # Initialize sequence tracking at 1 if this is the first admission for the year
            new_sequence = 1
            
        # 3. Format the final unique admission identifier string (e.g., ADM-2026-0001)
        admission_no = f"ADM-{current_year}-{new_sequence:04d}"
        
        # 4. Create and save the new admission record instance 
        # (the database row lock is automatically released once the transaction block exits)
        admission = AdmissionRecord.objects.create(
            student=student,
            class_level=class_level,
            admission_date=admission_date,
            admission_no=admission_no,
            admission_fee=admission_fee,
            admission_type=admission_type,
            remarks=remarks
        )
        
    return admission