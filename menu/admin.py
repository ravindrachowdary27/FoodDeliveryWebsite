from django.contrib import admin

from .models import FoodCategory, FoodItem, Offer


@admin.register(FoodCategory)
class FoodCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active")
    list_editable = ("is_active",)


@admin.register(FoodItem)
class FoodItemAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "rating", "is_available", "is_popular")
    list_filter = ("category", "is_available", "is_popular")
    list_editable = ("price", "is_available", "is_popular")
    search_fields = ("name", "description")
    ordering = ("category", "name")


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ("title", "code", "discount_percent", "minimum_order", "is_active")
    list_editable = ("discount_percent", "is_active")
    search_fields = ("title", "code")
