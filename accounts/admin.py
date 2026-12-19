from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth import get_user_model

from .models import CustomerProfile, DeliveryAddress


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "user", "phone")
    search_fields = ("full_name", "user__email", "phone")


@admin.register(DeliveryAddress)
class DeliveryAddressAdmin(admin.ModelAdmin):
    list_display = ("recipient_name", "user", "city", "pin_code", "is_default")
    search_fields = ("recipient_name", "user__email", "city", "pin_code")


admin.site.unregister(get_user_model())
admin.site.register(get_user_model(), BaseUserAdmin)
