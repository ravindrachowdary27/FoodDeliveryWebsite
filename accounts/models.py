from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models


phone_validator = RegexValidator(
    regex=r"^[6-9]\d{9}$",
    message="Enter a valid 10-digit Indian mobile number.",
)


class CustomerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    full_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=10, validators=[phone_validator], blank=True)

    def __str__(self):
        return self.full_name


class DeliveryAddress(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="addresses"
    )
    label = models.CharField(max_length=40, default="Home")
    recipient_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=10, validators=[phone_validator])
    address_line = models.CharField(max_length=240)
    city = models.CharField(max_length=80)
    pin_code = models.CharField(max_length=6)
    instructions = models.CharField(max_length=240, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_default", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "label", "address_line", "pin_code"],
                name="unique_saved_delivery_address",
            )
        ]

    def __str__(self):
        return f"{self.label} — {self.city}"
