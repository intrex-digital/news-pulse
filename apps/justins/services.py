"""Justin business logic / service layer (mirrors the Ticker workflow)."""
from django.db import transaction
from django.utils import timezone

from apps.audit.utils import log_action
from apps.justins.models import (
    STATUS_AIRED,
    STATUS_APPROVED,
    STATUS_DRAFT,
    STATUS_ON_AIR,
    STATUS_PENDING,
    STATUS_REJECTED,
    Justin,
)

EDITABLE_STATUSES = {STATUS_DRAFT, STATUS_REJECTED}


def _require_transition(justin: Justin, target: str) -> None:
    if not justin.can_transition_to(target):
        raise ValueError(f"Invalid transition: {justin.status} -> {target}")


@transaction.atomic
def create_justin(*, user, headline, subtext="", template="lower_third", style="primary",
                  animation="slide", position="bottom_left", duration=5, priority=0,
                  scheduled_start=None, scheduled_end=None) -> Justin:
    justin = Justin.objects.create(
        headline=headline, subtext=subtext, template=template, style=style,
        animation=animation, position=position, duration=duration, priority=priority,
        scheduled_start=scheduled_start, scheduled_end=scheduled_end,
        status=STATUS_DRAFT, created_by=user, updated_by=user,
    )
    log_action(action="create", entity_type="justin", entity_id=justin.id,
               description=f"Created justin: {headline[:80]}", request=None, actor=user)
    return justin


@transaction.atomic
def update_justin(justin: Justin, *, user, **fields) -> Justin:
    if justin.status not in EDITABLE_STATUSES:
        raise ValueError("Justin can only be edited in draft/rejected state.")
    for key, value in fields.items():
        if value is not None:
            setattr(justin, key, value)
    justin.updated_by = user
    justin.save()
    log_action(action="update", entity_type="justin", entity_id=justin.id,
               description="Updated justin fields", changes=fields, request=None, actor=user)
    return justin


@transaction.atomic
def submit_for_approval(justin: Justin, *, user) -> Justin:
    _require_transition(justin, STATUS_PENDING)
    justin.status = STATUS_PENDING
    justin.updated_by = user
    justin.save()
    log_action(action="update", entity_type="justin", entity_id=justin.id,
               description="Submitted for approval", request=None, actor=user)
    return justin


@transaction.atomic
def approve_justin(justin: Justin, *, user) -> Justin:
    _require_transition(justin, STATUS_APPROVED)
    justin.status = STATUS_APPROVED
    justin.approved_by = user
    justin.approved_at = timezone.now()
    justin.updated_by = user
    justin.save()
    log_action(action="approve", entity_type="justin", entity_id=justin.id,
               description="Approved justin", request=None, actor=user)
    return justin


@transaction.atomic
def reject_justin(justin: Justin, *, user, reason: str = "") -> Justin:
    _require_transition(justin, STATUS_REJECTED)
    justin.status = STATUS_REJECTED
    justin.updated_by = user
    justin.save()
    log_action(action="update", entity_type="justin", entity_id=justin.id,
               description=f"Rejected justin: {reason}", request=None, actor=user)
    return justin


@transaction.atomic
def set_on_air(justin: Justin, *, user) -> Justin:
    _require_transition(justin, STATUS_ON_AIR)
    justin.status = STATUS_ON_AIR
    justin.updated_by = user
    justin.save()
    log_action(action="update", entity_type="justin", entity_id=justin.id,
               description="Set justin on air", request=None, actor=user)
    return justin


@transaction.atomic
def set_aired(justin: Justin, *, user) -> Justin:
    _require_transition(justin, STATUS_AIRED)
    justin.status = STATUS_AIRED
    justin.updated_by = user
    justin.save()
    log_action(action="update", entity_type="justin", entity_id=justin.id,
               description="Marked justin aired", request=None, actor=user)
    return justin


@transaction.atomic
def recall_justin(justin: Justin, *, user) -> Justin:
    _require_transition(justin, STATUS_DRAFT)
    justin.status = STATUS_DRAFT
    justin.updated_by = user
    justin.save()
    log_action(action="update", entity_type="justin", entity_id=justin.id,
               description="Recalled justin to draft", request=None, actor=user)
    return justin


@transaction.atomic
def delete_justin(justin: Justin, *, user) -> None:
    justin.soft_delete()
    justin.updated_by = user
    justin.save(update_fields=["updated_by"])
    log_action(action="delete", entity_type="justin", entity_id=justin.id,
               description="Soft-deleted justin", request=None, actor=user)
