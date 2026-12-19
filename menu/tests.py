from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import FoodCategory, FoodItem

User = get_user_model()


class MenuSearchTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="menu@example.com",
            email="menu@example.com",
            password="Secure!Pass2026",
        )
        self.client.force_login(self.user)
        breakfast, _ = FoodCategory.objects.get_or_create(
            name=FoodCategory.BREAKFAST
        )
        lunch, _ = FoodCategory.objects.get_or_create(name=FoodCategory.LUNCH)
        self.breakfast_item = FoodItem.objects.create(
            category=breakfast,
            name="Filter Test Dosa",
            description="Crisp rice crepe.",
            price="42.00",
            is_available=True,
        )
        self.lunch_item = FoodItem.objects.create(
            category=lunch,
            name="Filter Test Rice",
            description="Comforting lemon rice.",
            price="70.00",
            is_available=False,
        )

    def test_guest_can_open_homepage_and_menu(self):
        self.client.logout()
        for route in [
            reverse("menu:root"),
            reverse("menu:home"),
            reverse("menu:catalog"),
            reverse("menu:category", kwargs={"category_name": "breakfast"}),
        ]:
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, "Sign in")

    def test_search_category_availability_and_price_sort_are_database_filters(self):
        response = self.client.get(
            reverse("menu:catalog"),
            {"q": "Filter Test", "category": "breakfast", "available": "1", "sort": "-price"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["items"]), [self.breakfast_item])

        response = self.client.get(
            reverse("menu:catalog"),
            {"q": "Filter Test", "category": "lunch", "available": "1"},
        )
        self.assertEqual(list(response.context["items"]), [])
