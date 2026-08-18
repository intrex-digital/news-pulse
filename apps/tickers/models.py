"""Ticker domain model.

A Ticker is a scrolling crawl item sent to the CG (character generator).
Tickers move through an explicit approval workflow before going on air so
that a CG DataLink server can safely poll for `approved`/`on_air` rows.
"""
import uuid

from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel

# ----- Status workflow -----
STATUS_DRAFT = "draft"
STATUS_PENDING = "pending"
STATUS_APPROVED = "approved"
STATUS_ON_AIR = "on_air"
STATUS_AIRED = "aired"
STATUS_REJECTED = "rejected"

TICKER_STATUS_CHOICES = [
    (STATUS_DRAFT, "Draft"),
    (STATUS_PENDING, "Pending Approval"),
    (STATUS_APPROVED, "Approved"),
    (STATUS_ON_AIR, "On Air"),
    (STATUS_AIRED, "Aired"),
    (STATUS_REJECTED, "Rejected"),
]

# Statuses a CG DataLink server should consider "broadcastable".
LIVE_STATUSES = [STATUS_APPROVED, STATUS_ON_AIR]

# ----- Visual style -----
STYLE_PRIMARY = "primary"
STYLE_SECONDARY = "secondary"
STYLE_SUCCESS = "success"
STYLE_WARNING = "warning"
STYLE_DANGER = "danger"
STYLE_INFO = "info"

TICKER_STYLE_CHOICES = [
    (STYLE_PRIMARY, "Primary"),
    (STYLE_SECONDARY, "Secondary"),
    (STYLE_SUCCESS, "Success"),
    (STYLE_WARNING, "Warning"),
    (STYLE_DANGER, "Danger"),
    (STYLE_INFO, "Info"),
]

# Allowed state transitions (state machine).
TRANSITIONS = {
    STATUS_DRAFT: {STATUS_PENDING, STATUS_REJECTED},
    STATUS_PENDING: {STATUS_APPROVED, STATUS_REJECTED, STATUS_DRAFT},
    STATUS_APPROVED: {STATUS_ON_AIR, STATUS_DRAFT},
    STATUS_ON_AIR: {STATUS_AIRED},
    STATUS_AIRED: {STATUS_DRAFT},
    STATUS_REJECTED: {STATUS_DRAFT},
}


class TickerQuerySet(models.QuerySet):
    """Custom queryset helpers for the CG pull contract."""

    def live(self):
        """Rows the CG DataLink server should broadcast right now."""
        now = timezone.now()
        return self.filter(
            is_deleted=False,
            status__in=LIVE_STATUSES,
        ).filter(
            models.Q(scheduled_start__isnull=True) | models.Q(scheduled_start__lte=now)
        ).filter(
            models.Q(scheduled_end__isnull=True) | models.Q(scheduled_end__gte=now)
        )

    def active(self):
        return self.filter(is_deleted=False)

    def by_status(self, status):
        return self.filter(is_deleted=False, status=status)


class Ticker(BaseModel):
    """A single news ticker / crawl item."""

    text = models.TextField(help_text="Crawl text displayed on air.")
    priority = models.IntegerField(
        default=0,
        db_index=True,
        help_text="Higher priority sorts first within the board and CG queue.",
    )
    status = models.CharField(
        max_length=20,
        choices=TICKER_STATUS_CHOICES,
        default=STATUS_DRAFT,
        db_index=True,
    )
    style = models.CharField(
        max_length=20,
        choices=TICKER_STYLE_CHOICES,
        default=STYLE_PRIMARY,
    )
    loop_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of times to loop. 0 = continuous until scheduled end.",
    )
    scheduled_start = models.DateTimeField(
        null=True, blank=True, db_index=True,
        help_text="When the ticker becomes eligible to air.",
    )
    scheduled_end = models.DateTimeField(
        null=True, blank=True, db_index=True,
        help_text="When the ticker stops being eligible to air.",
    )
    approved_by = models.ForeignKey(
        "auth.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    objects = TickerQuerySet.as_manager()

    class Meta:
        ordering = ["-priority", "-created_at"]
        verbose_name = "Ticker"
        verbose_name_plural = "Tickers"
        indexes = [
            models.Index(fields=["status", "priority"]),
            models.Index(fields=["status", "scheduled_start"]),
        ]

    def __str__(self) -> str:
        return f"Ticker #{self.id} ({self.get_status_display()})"

    def can_transition_to(self, target: str) -> bool:
        """Return True if moving to ``target`` status is allowed."""
        return target in TRANSITIONS.get(self.status, set())

    @property
    def is_live(self) -> bool:
        """Whether the CG should currently broadcast this ticker."""
        now = timezone.now()
        if self.status not in LIVE_STATUSES or self.is_deleted:
            return False
        if self.scheduled_start and self.scheduled_start > now:
            return False
        if self.scheduled_end and self.scheduled_end < now:
            return False
        return True

    @property
    def status_badge(self) -> str:
        """Bootstrap contextual class for the status badge."""
        return {
            STATUS_DRAFT: "secondary",
            STATUS_PENDING: "warning",
            STATUS_APPROVED: "success",
            STATUS_ON_AIR: "primary",
            STATUS_AIRED: "info",
            STATUS_REJECTED: "danger",
        }.get(self.status, "secondary")
