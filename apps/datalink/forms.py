from django import forms

from apps.datalink.models import DataLinkConnection


class DataLinkForm(forms.ModelForm):
    """Create/edit a DataLink connection. Password is encrypted on save."""

    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
        help_text="DB password for the CG read-only role. Required on create; blank keeps existing on edit.",
    )

    class Meta:
        model = DataLinkConnection
        fields = ["name", "host", "port", "db_name", "db_user", "enabled", "description"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "host": forms.TextInput(attrs={"class": "form-control", "placeholder": "db.news-pulse.tv"}),
            "port": forms.NumberInput(attrs={"class": "form-control"}),
            "db_name": forms.TextInput(attrs={"class": "form-control"}),
            "db_user": forms.TextInput(attrs={"class": "form-control"}),
            "enabled": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["password"].required = False
            self.fields["password"].widget.attrs["placeholder"] = "leave blank to keep current"

    def clean(self):
        cleaned = super().clean()
        if not self.instance.pk and not cleaned.get("password"):
            raise forms.ValidationError("Password is required when creating a connection.")
        return cleaned
