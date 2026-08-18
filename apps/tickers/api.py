"""DRF serializers and views for the CG DataLink read contract.

These read-only endpoints are an alternative to direct DB access for the CG
server or external consumers. Authentication uses a Django REST Framework
token (see /admin for Token creation) — never the staff password.
"""
from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated

from apps.tickers.models import Ticker


class TickerSerializer(serializers.ModelSerializer):
    """Public broadcast shape consumed by the CG DataLink server."""

    class Meta:
        model = Ticker
        fields = [
            "id", "text", "priority", "style", "loop_count",
            "status", "scheduled_start", "scheduled_end", "approved_at",
            "created_at", "updated_at",
        ]


class LiveTickerViewSet(viewsets.ReadOnlyModelViewSet):
    """Returns only tickers that are currently broadcastable."""

    serializer_class = TickerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Ticker.objects.live().select_related("approved_by")
