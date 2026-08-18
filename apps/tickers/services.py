"""Ticker business logic / service layer.

Centralises workflow transitions and audit logging so views and APIs stay
thin. All mutating operations must go through these functions.
"""
from django.db import transaction
from django.utils import timezone

from apps.audit.utils import log_action
from apps.tickers.models import (
    STATUS_AIRED,
    STATUS_APPROVED,
    STATUS_DRAFT,
    STATUS_ON_AIR,
    STATUS_PENDING,
    STATUS_REJECTED,
    Ticker,
)

EDITABLE_STATUSES = {STATUS_DRAFT, STATUS_REJECTED}


def _require_transition(ticker: Ticker, target: str) -> None:
    if not ticker.can_transition_to(target):
        raise ValueError(
            f"Invalid transition: {ticker.status} -> {target}"
        )


@transaction.atomic
def create_ticker(*, user, text, style="primary", priority=0, loop_count=0,
                  scheduled_start=None, scheduled_end=None) -> Ticker:
    """Create a new ticker in DRAFT status."""
    ticker = Ticker.objects.create(
        text=text,
        style=style,
        priority=priority,
        loop_count=loop_count,
        scheduled_start=scheduled_start,
        scheduled_end=scheduled_end,
        status=STATUS_DRAFT,
        created_by=user,
        updated_by=user,
    )
    log_action(
        action="create", entity_type="ticker", entity_id=ticker.id,
        description=f"Created ticker: {text[:80]}", request=None, actor=user,
    )
    return ticker


@transaction.atomic
def update_ticker(ticker: Ticker, *, user, **fields) -> Ticker:
    """Update editable fields. Only allowed in DRAFT/REJECTED states."""
    if ticker.status not in EDITABLE_STATUSES:
        raise ValueError("Ticker can only be edited in draft/rejected state.")
    for key, value in fields.items():
        if value is not None:
            setattr(ticker, key, value)
    ticker.updated_by = user
    ticker.save()
    log_action(
        action="update", entity_type="ticker", entity_id=ticker.id,
        description="Updated ticker fields", changes=fields, request=None, actor=user,
    )
    return ticker


@transaction.atomic
def submit_for_approval(ticker: Ticker, *, user) -> Ticker:
    _require_transition(ticker, STATUS_PENDING)
    ticker.status = STATUS_PENDING
    ticker.updated_by = user
    ticker.save()
    log_action(action="update", entity_type="ticker", entity_id=ticker.id,
               description="Submitted for approval", request=None, actor=user)
    return ticker


@transaction.atomic
def approve_ticker(ticker: Ticker, *, user) -> Ticker:
    _require_transition(ticker, STATUS_APPROVED)
    ticker.status = STATUS_APPROVED
    ticker.approved_by = user
    ticker.approved_at = timezone.now()
    ticker.updated_by = user
    ticker.save()
    log_action(action="approve", entity_type="ticker", entity_id=ticker.id,
               description="Approved ticker", request=None, actor=user)
    return ticker


@transaction.atomic
def reject_ticker(ticker: Ticker, *, user, reason: str = "") -> Ticker:
    _require_transition(ticker, STATUS_REJECTED)
    ticker.status = STATUS_REJECTED
    ticker.updated_by = user
    ticker.save()
    log_action(action="update", entity_type="ticker", entity_id=ticker.id,
               description=f"Rejected ticker: {reason}", request=None, actor=user)
    return ticker


@transaction.atomic
def set_on_air(ticker: Ticker, *, user) -> Ticker:
    _require_transition(ticker, STATUS_ON_AIR)
    ticker.status = STATUS_ON_AIR
    ticker.updated_by = user
    ticker.save()
    log_action(action="update", entity_type="ticker", entity_id=ticker.id,
               description="Set ticker on air", request=None, actor=user)
    return ticker


@transaction.atomic
def set_aired(ticker: Ticker, *, user) -> Ticker:
    _require_transition(ticker, STATUS_AIRED)
    ticker.status = STATUS_AIRED
    ticker.updated_by = user
    ticker.save()
    log_action(action="update", entity_type="ticker", entity_id=ticker.id,
               description="Marked ticker aired", request=None, actor=user)
    return ticker


@transaction.atomic
def recall_ticker(ticker: Ticker, *, user) -> Ticker:
    """Pull a ticker back to DRAFT for further editing."""
    _require_transition(ticker, STATUS_DRAFT)
    ticker.status = STATUS_DRAFT
    ticker.updated_by = user
    ticker.save()
    log_action(action="update", entity_type="ticker", entity_id=ticker.id,
               description="Recalled ticker to draft", request=None, actor=user)
    return ticker


@transaction.atomic
def delete_ticker(ticker: Ticker, *, user) -> None:
    """Soft-delete a ticker and record the audit event."""
    ticker.soft_delete()
    ticker.updated_by = user
    ticker.save(update_fields=["updated_by"])
    log_action(action="delete", entity_type="ticker", entity_id=ticker.id,
               description="Soft-deleted ticker", request=None, actor=user)
