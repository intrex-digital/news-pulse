"""DRF read-only endpoint for the CG DataLink pull (Justins)."""
from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated

from apps.justins.models import Justin


class JustinSerializer(serializers.ModelSerializer):
    """Public broadcast shape for lower-third graphics."""

    class Meta:
        model = Justin
        fields = [
            "id", "headline", "subtext", "template", "style", "animation",
            "position", "duration", "priority", "status",
            "scheduled_start", "scheduled_end", "approved_at",
            "created_at", "updated_at",
        ]


class LiveJustinViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = JustinSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Justin.objects.live().select_related("approved_by")
