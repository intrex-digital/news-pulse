"""Justin (lower-third CG graphic) domain model.

A Justin is an on-air lower-third / graphic element rendered by the CG.
It mirrors the Ticker workflow (draft → approved → on air → aired) so the
CG DataLink server can poll the same way.
"""
import uuid

from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel

# ----- Status workflow (kept identical to Ticker for a uniform CG contract) -----
STATUS_DRAFT = "draft"
STATUS_PENDING = "pending"
STATUS_APPROVED = "approved"
STATUS_ON_AIR = "on_air"
STATUS_AIRED = "aired"
STATUS_REJECTED = "rejected"

JUSTIN_STATUS_CHOICES = [
    (STATUS_DRAFT, "Draft"),
    (STATUS_PENDING, "Pending Approval"),
    (STATUS_APPROVED, "Approved"),
    (STATUS_ON_AIR, "On Air"),
    (STATUS_AIRED, "Aired"),
    (STATUS_REJECTED, "Rejected"),
]

LIVE_STATUSES = [STATUS_APPROVED, STATUS_ON_AIR]

# ----- Template (CG layout) -----
TEMPLATE_NAME_TITLE = "name_title"
TEMPLATE_LOWER_THIRD = "lower_third"
TEMPLATE_SNIPE = "snipe"
TEMPLATE_BUG = "bug"
TEMPLATE_FULLSCREEN = "fullscreen"
TEMPLATE_BREAK = "break"

JUSTIN_TEMPLATE_CHOICES = [
    (TEMPLATE_NAME_TITLE, "Name / Title"),
    (TEMPLATE_LOWER_THIRD, "Lower Third"),
    (TEMPLATE_SNIPE, "Snipe"),
    (TEMPLATE_BUG, "Bug"),
    (TEMPLATE_FULLSCREEN, "Fullscreen"),
    (TEMPLATE_BREAK, "Break"),
]

# ----- Visual style -----
STYLE_PRIMARY = "primary"
STYLE_SECONDARY = "secondary"
STYLE_SUCCESS = "success"
STYLE_WARNING = "warning"
STYLE_DANGER = "danger"
STYLE_INFO = "info"

JUSTIN_STYLE_CHOICES = [
    (STYLE_PRIMARY, "Primary"),
    (STYLE_SECONDARY, "Secondary"),
    (STYLE_SUCCESS, "Success"),
    (STYLE_WARNING, "Warning"),
    (STYLE_DANGER, "Danger"),
    (STYLE_INFO, "Info"),
]

# ----- Animation -----
ANIM_SLIDE = "slide"
ANIM_FADE = "fade"
ANIM_POP = "pop"

JUSTIN_ANIMATION_CHOICES = [
    (ANIM_SLIDE, "Slide"),
    (ANIM_FADE, "Fade"),
    (ANIM_POP, "Pop"),
]

# ----- Screen position -----
POS_BOTTOM_LEFT = "bottom_left"
POS_BOTTOM_RIGHT = "bottom_right"
POS_BOTTOM_CENTER = "bottom_center"
POS_TOP_LEFT = "top_left"
POS_TOP_RIGHT = "top_right"
POS_CENTER = "center"

JUSTIN_POSITION_CHOICES = [
    (POS_BOTTOM_LEFT, "Bottom Left"),
    (POS_BOTTOM_RIGHT, "Bottom Right"),
    (POS_BOTTOM_CENTER, "Bottom Center"),
    (POS_TOP_LEFT, "Top Left"),
    (POS_TOP_RIGHT, "Top Right"),
    (POS_CENTER, "Center"),
]

TRANSITIONS = {
    STATUS_DRAFT: {STATUS_PENDING, STATUS_REJECTED},
    STATUS_PENDING: {STATUS_APPROVED, STATUS_REJECTED, STATUS_DRAFT},
    STATUS_APPROVED: {STATUS_ON_AIR, STATUS_DRAFT},
    STATUS_ON_AIR: {STATUS_AIRED},
    STATUS_AIRED: {STATUS_DRAFT},
    STATUS_REJECTED: {STATUS_DRAFT},
}


class JustinQuerySet(models.QuerySet):
    """Custom queryset helpers for the CG pull contract."""

    def live(self):
        now = timezone.now()
        return self.filter(is_deleted=False, status__in=LIVE_STATUSES).filter(
            models.Q(scheduled_start__isnull=True) | models.Q(scheduled_start__lte=now)
        ).filter(
            models.Q(scheduled_end__isnull=True) | models.Q(scheduled_end__gte=now)
        )

    def active(self):
        return self.filter(is_deleted=False)

    def by_status(self, status):
        return self.filter(is_deleted=False, status=status)


class Justin(BaseModel):
    """A lower-third / CG graphic element."""

    headline = models.CharField(max_length=200, help_text="Primary line shown on the graphic.")
    subtext = models.CharField(max_length=200, blank=True, help_text="Secondary line (optional).")
    template = models.CharField(
        max_length=20, choices=JUSTIN_TEMPLATE_CHOICES, default=TEMPLATE_LOWER_THIRD,
    )
    style = models.CharField(max_length=20, choices=JUSTIN_STYLE_CHOICES, default=STYLE_PRIMARY)
    animation = models.CharField(max_length=20, choices=JUSTIN_ANIMATION_CHOICES, default=ANIM_SLIDE)
    position = models.CharField(max_length=20, choices=JUSTIN_POSITION_CHOICES, default=POS_BOTTOM_LEFT)
    duration = models.PositiveIntegerField(
        default=5, help_text="On-air duration in seconds."
    )
    priority = models.IntegerField(default=0, db_index=True)
    status = models.CharField(
        max_length=20, choices=JUSTIN_STATUS_CHOICES, default=STATUS_DRAFT, db_index=True
    )
    scheduled_start = models.DateTimeField(null=True, blank=True, db_index=True)
    scheduled_end = models.DateTimeField(null=True, blank=True, db_index=True)
    approved_by = models.ForeignKey(
        "auth.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    objects = JustinQuerySet.as_manager()

    class Meta:
        ordering = ["-priority", "-created_at"]
        verbose_name = "Justin"
        verbose_name_plural = "Justins"
        indexes = [
            models.Index(fields=["status", "priority"]),
            models.Index(fields=["status", "scheduled_start"]),
        ]

    def __str__(self) -> str:
        return f"Justin #{self.id} ({self.get_status_display()})"

    def can_transition_to(self, target: str) -> bool:
        return target in TRANSITIONS.get(self.status, set())

    @property
    def is_live(self) -> bool:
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
        return {
            STATUS_DRAFT: "secondary",
            STATUS_PENDING: "warning",
            STATUS_APPROVED: "success",
            STATUS_ON_AIR: "primary",
            STATUS_AIRED: "info",
            STATUS_REJECTED: "danger",
        }.get(self.status, "secondary")
