from django.urls import path

from . import views

app_name = "cart"
urlpatterns = [
    path("", views.detail, name="detail"),
    path("add/<int:food_id>/", views.add, name="add"),
    path("item/<int:item_id>/", views.update, name="update"),
]
