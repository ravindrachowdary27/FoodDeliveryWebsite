import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from accounts.models import DeliveryAddress
from menu.models import FoodItem


class Order(models.Model):
    class Status(models.TextChoices):
        PLACED = "placed", "Order placed"
        CONFIRMED = "confirmed", "Order confirmed"
        PREPARING = "preparing", "Preparing food"
        OUT_FOR_DELIVERY = "out_for_delivery", "Out for delivery"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    class PaymentMethod(models.TextChoices):
        COD = "cod", "Cash on delivery"
        UPI = "upi", "UPI (not yet enabled)"
        ONLINE = "online", "Online (not yet enabled)"

    class PaymentStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="orders",
    )
    address = models.ForeignKey(
        DeliveryAddress, null=True, blank=True, on_delete=models.SET_NULL
    )
    recipient_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=10)
    address_line = models.CharField(max_length=240)
    city = models.CharField(max_length=80)
    pin_code = models.CharField(max_length=6)
    instructions = models.CharField(max_length=240, blank=True)
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.PLACED
    )
    payment_method = models.CharField(
        max_length=12, choices=PaymentMethod.choices, default=PaymentMethod.COD
    )
    payment_status = models.CharField(
        max_length=12, choices=PaymentStatus.choices, default=PaymentStatus.PENDING
    )
    subtotal = models.DecimalField(max_digits=9, decimal_places=2)
    delivery_charge = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=9, decimal_places=2)
    offer = models.ForeignKey("menu.Offer", null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(subtotal__gte=0), name="order_subtotal_nonnegative"),
            models.CheckConstraint(condition=models.Q(delivery_charge__gte=0), name="order_delivery_nonnegative"),
            models.CheckConstraint(condition=models.Q(discount__gte=0), name="order_discount_nonnegative"),
            models.CheckConstraint(condition=models.Q(total__gte=0), name="order_total_nonnegative"),
        ]

    def __str__(self):
        return f"Order {str(self.id)[:8].upper()} — {self.user}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    food = models.ForeignKey(FoodItem, null=True, blank=True, on_delete=models.SET_NULL)
    food_name = models.CharField(max_length=100)
    unit_price = models.DecimalField(max_digits=7, decimal_places=2)
    quantity = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gte=1), name="order_quantity_positive"),
            models.CheckConstraint(condition=models.Q(unit_price__gte=0), name="order_unit_price_nonnegative"),
        ]

    @property
    def line_total(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return f"{self.quantity} × {self.food_name}"
