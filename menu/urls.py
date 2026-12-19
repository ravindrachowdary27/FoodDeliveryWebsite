from django.urls import path

from . import views

app_name = "menu"
urlpatterns = [
    path("", views.home, name="root"),
    path("home/", views.home, name="home"),
    path("menu/", views.catalog, name="catalog"),
    path("category/<str:category_name>/", views.catalog, name="category"),
]
