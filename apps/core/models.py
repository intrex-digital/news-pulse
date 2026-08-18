"""Abstract base models shared by all business entities.

Adds audit fields (created_at/updated_at/created_by/updated_by) and a
soft-delete flag. UUID primary keys are used for external references.
"""
from typing import Any

import uuid

from django.db import models
from django.utils import timezone


class UUIDModel(models.Model):
    """Abstract base providing a UUID primary key."""

    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)

    class Meta:
        abstract = True


class TimestampedModel(models.Model):
    """Abstract base with creation/update audit timestamps."""

    created_at = models.DateTimeField(default=timezone.now, editable=False, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class AuditFieldsModel(models.Model):
    """Abstract base adding created_by / updated_by references."""

    created_by = models.ForeignKey(
        "auth.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    updated_by = models.ForeignKey(
        "auth.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    class Meta:
        abstract = True


class SoftDeleteModel(models.Model):
    """Abstract base providing reversible soft deletes."""

    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def soft_delete(self, using: Any = None) -> None:
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(using=using)

    def restore(self, using: Any = None) -> None:
        self.is_deleted = False
        self.deleted_at = None
        self.save(using=using)


class BaseQuerySet(models.QuerySet):
    """Shared queryset helpers for all business models."""

    def active(self):
        return self.filter(is_deleted=False)


class BaseModel(UUIDModel, TimestampedModel, AuditFieldsModel, SoftDeleteModel):
    """Convenience base combining UUID, timestamps, audit and soft-delete."""

    objects = BaseQuerySet.as_manager()

    class Meta:
        abstract = True
