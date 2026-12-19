from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class FoodCategory(models.Model):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"
    CATEGORY_CHOICES = [
        (BREAKFAST, "Breakfast"),
        (LUNCH, "Lunch"),
        (DINNER, "Dinner"),
    ]
    name = models.CharField(max_length=20, choices=CATEGORY_CHOICES, unique=True)
    tagline = models.CharField(max_length=100, blank=True)
    image_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "food categories"

    def __str__(self):
        return self.get_name_display()


class FoodItem(models.Model):
    category = models.ForeignKey(
        FoodCategory, on_delete=models.PROTECT, related_name="items"
    )
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=240)
    price = models.DecimalField(
        max_digits=7, decimal_places=2, validators=[MinValueValidator(0)]
    )
    image = models.ImageField(upload_to="food/", blank=True)
    image_url = models.URLField(blank=True)
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=4.7)
    is_vegetarian = models.BooleanField(default=True)
    is_available = models.BooleanField(default=True)
    is_popular = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["category", "name"], name="unique_food_per_category"
            ),
            models.CheckConstraint(
                condition=models.Q(price__gte=0), name="food_price_nonnegative"
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.category})"


class Offer(models.Model):
    title = models.CharField(max_length=100)
    code = models.CharField(max_length=24, unique=True)
    description = models.CharField(max_length=240)
    discount_percent = models.PositiveSmallIntegerField(
        default=10, validators=[MaxValueValidator(100)]
    )
    minimum_order = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(discount_percent__lte=100),
                name="offer_discount_at_most_100",
            ),
            models.CheckConstraint(
                condition=models.Q(minimum_order__gte=0),
                name="offer_minimum_order_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.code} — {self.title}"
