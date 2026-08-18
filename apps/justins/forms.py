from django import forms

from apps.justins.models import Justin, JUSTIN_TEMPLATE_CHOICES, JUSTIN_STYLE_CHOICES, \
    JUSTIN_ANIMATION_CHOICES, JUSTIN_POSITION_CHOICES


class JustinForm(forms.ModelForm):
    """Create/edit form for a lower-third graphic."""

    class Meta:
        model = Justin
        fields = [
            "headline", "subtext", "template", "style", "animation",
            "position", "duration", "priority", "scheduled_start", "scheduled_end",
        ]
        widgets = {
            "headline": forms.TextInput(attrs={"class": "form-control", "placeholder": "Primary line…"}),
            "subtext": forms.TextInput(attrs={"class": "form-control", "placeholder": "Secondary line (optional)…"}),
            "template": forms.Select(attrs={"class": "form-select"}),
            "style": forms.Select(attrs={"class": "form-select"}),
            "animation": forms.Select(attrs={"class": "form-select"}),
            "position": forms.Select(attrs={"class": "form-select"}),
            "duration": forms.NumberInput(attrs={"class": "form-control"}),
            "priority": forms.NumberInput(attrs={"class": "form-control"}),
            "scheduled_start": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
            "scheduled_end": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
        }
