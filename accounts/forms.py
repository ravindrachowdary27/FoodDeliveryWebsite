from django import forms
from django.contrib.auth import get_user_model

from .models import CustomerProfile, DeliveryAddress

User = get_user_model()


class SignInForm(forms.Form):
    identifier = forms.CharField(label="Email or username")
    password = forms.CharField(widget=forms.PasswordInput)


class ProfileForm(forms.ModelForm):
    email = forms.EmailField()

    class Meta:
        model = CustomerProfile
        fields = ["full_name", "phone"]

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if user:
            self.fields["email"].initial = user.email

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError("That email is already associated with an account.")
        return email

    def save(self, commit=True):
        profile = super().save(commit=commit)
        self.user.email = self.cleaned_data["email"]
        self.user.username = self.cleaned_data["email"]
        if commit:
            self.user.save(update_fields=["email", "username"])
        return profile


class DeliveryAddressForm(forms.ModelForm):
    class Meta:
        model = DeliveryAddress
        fields = [
            "label",
            "recipient_name",
            "phone",
            "address_line",
            "city",
            "pin_code",
            "instructions",
            "is_default",
        ]
        widgets = {
            "instructions": forms.TextInput(attrs={"placeholder": "Landmark, gate code, etc."}),
        }

    def clean_pin_code(self):
        pin = self.cleaned_data["pin_code"]
        if not pin.isdigit() or len(pin) != 6:
            raise forms.ValidationError("Enter a valid 6-digit PIN code.")
        return pin
