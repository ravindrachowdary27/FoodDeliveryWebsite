from django.urls import path

from . import views

app_name = "orders"
urlpatterns = [
    path("checkout/", views.checkout, name="checkout"),
    path("", views.history, name="history"),
    path("<uuid:order_id>/", views.tracking, name="tracking"),
    path("<uuid:order_id>/confirmation/", views.confirmation, name="confirmation"),
]
