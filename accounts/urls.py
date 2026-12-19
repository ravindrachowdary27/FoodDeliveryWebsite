from django.urls import path

from . import views

app_name = "accounts"
urlpatterns = [
    path("login/", views.access, name="login"),
    path("logout/", views.sign_out, name="logout"),
    path("profile/", views.profile, name="profile"),
    path("addresses/add/", views.add_address, name="add_address"),
    path("addresses/<int:address_id>/delete/", views.delete_address, name="delete_address"),
]
