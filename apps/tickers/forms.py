from django import forms

from apps.tickers.models import Ticker, TICKER_STYLE_CHOICES


class TickerForm(forms.ModelForm):
    """Create/edit form for ticker content (workflow status is managed separately)."""

    class Meta:
        model = Ticker
        fields = ["text", "style", "priority", "loop_count", "scheduled_start", "scheduled_end"]
        widgets = {
            "text": forms.Textarea(attrs={"rows": 3, "class": "form-control",
                                          "placeholder": "Enter crawl text…"}),
            "style": forms.Select(attrs={"class": "form-select"}),
            "priority": forms.NumberInput(attrs={"class": "form-control"}),
            "loop_count": forms.NumberInput(attrs={"class": "form-control"}),
            "scheduled_start": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
            "scheduled_end": forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
        }
        labels = {
            "loop_count": "Loop count (0 = continuous)",
        }
