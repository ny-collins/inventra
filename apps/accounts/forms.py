"""Forms for user registration, login, and business profile settings."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from apps.accounts.models import BusinessProfile

User = get_user_model()


class BootstrapFormMixin:
    """Apply Bootstrap 5 classes to form widgets consistently."""

    def _apply_bootstrap_classes(self) -> None:
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "form-check-input")
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault("class", "form-select")
            else:
                widget.attrs.setdefault("class", "form-control")


class RegisterForm(BootstrapFormMixin, UserCreationForm):
    """User registration form capturing business name alongside credentials."""

    business_name = forms.CharField(max_length=120, required=True, label="Business / Shop Name")
    email = forms.EmailField(required=True)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "business_name")

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

    def save(self, commit: bool = True):
        user = super().save(commit=commit)
        if commit:
            profile, _ = BusinessProfile.objects.get_or_create(user=user)
            profile.business_name = self.cleaned_data["business_name"].strip()
            profile.save(update_fields=["business_name"])
        return user


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    """Styled authentication form."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class BusinessProfileForm(BootstrapFormMixin, forms.ModelForm):
    """Form for updating business profile preferences."""

    class Meta:
        model = BusinessProfile
        fields = ("business_name", "currency_symbol", "default_low_stock_threshold")

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()
