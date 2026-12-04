from django.db import transaction
from .models import Notice, NoticeDistribution


# ==============================================================================
# SECTION 1: NOTICE BUSINESS LOGIC & SERVICE FUNCTIONS
# ==============================================================================

@transaction.atomic
def create_notice(*, sender, title, message, priority, target_type, target_id=None):
    """
    Atomically creates a new notice record along with its associated
    distribution target rules within a database transaction block.
    """
    notice = Notice.objects.create(
        sender=sender,
        title=title,
        message=message,
        priority=priority
    )

    # Handle teacher broadcasting to all assigned/managed class sections
    if target_type == 'ALL_TAUGHT_SECTIONS' and hasattr(sender, 'teacher_profile'):
        teacher = sender.teacher_profile
        section_ids = set(teacher.subject_allocations.values_list('class_section_id', flat=True))
        try:
            if teacher.managed_class:
                section_ids.add(teacher.managed_class.id)
        except Exception:
            pass

        for sec_id in section_ids:
            NoticeDistribution.objects.create(
                notice=notice,
                target_type='CLASS_SECTION',
                target_id=sec_id
            )
    else:
        NoticeDistribution.objects.create(
            notice=notice,
            target_type=target_type,
            target_id=target_id if target_id else None
        )
    return notice


@transaction.atomic
def update_notice(*, notice, title, message, priority, target_type, target_id=None):
    """
    Atomically updates an existing notice's content and resets its distribution
    targets to reflect new recipient scopes within a database transaction block.
    """
    notice.title = title
    notice.message = message
    notice.priority = priority
    notice.save()

    notice.distributions.all().delete()

    sender = notice.sender
    if target_type == 'ALL_TAUGHT_SECTIONS' and hasattr(sender, 'teacher_profile'):
        teacher = sender.teacher_profile
        section_ids = set(teacher.subject_allocations.values_list('class_section_id', flat=True))
        try:
            if teacher.managed_class:
                section_ids.add(teacher.managed_class.id)
        except Exception:
            pass

        for sec_id in section_ids:
            NoticeDistribution.objects.create(
                notice=notice,
                target_type='CLASS_SECTION',
                target_id=sec_id
            )
    else:
        NoticeDistribution.objects.create(
            notice=notice,
            target_type=target_type,
            target_id=target_id if target_id else None
        )
    return notice


def delete_notice(*, notice):
    """
    Permanently deletes a specified notice instance and its related distribution
    rules from the database.
    """
    notice.delete()