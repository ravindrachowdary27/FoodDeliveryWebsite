from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from menu.models import FoodCategory, FoodItem

from .models import Cart, CartItem

User = get_user_model()


class CartFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="cart@example.com",
            email="cart@example.com",
            password="Secure!Pass2026",
        )
        category, _ = FoodCategory.objects.get_or_create(name=FoodCategory.BREAKFAST)
        self.food = FoodItem.objects.create(
            category=category,
            name="Cart Test Upma",
            description="Fresh, savoury upma.",
            price=Decimal("52.50"),
            is_available=True,
        )
        self.cart = Cart.objects.create(user=self.user)
        self.client.force_login(self.user)

    def test_add_and_quantity_update_return_server_calculated_totals(self):
        add_response = self.client.post(
            reverse("cart:add", kwargs={"food_id": self.food.pk}),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(add_response.status_code, 200)
        self.assertEqual(add_response.json()["item_count"], 1)

        item = CartItem.objects.get(cart=self.cart, food=self.food)
        response = self.client.post(
            reverse("cart:update", kwargs={"item_id": item.pk}),
            {"action": "increase"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["quantity"], 2)
        self.assertEqual(response.json()["line_total"], "105.00")
        self.assertEqual(response.json()["subtotal"], "105.00")

    def test_unavailable_food_cannot_be_added(self):
        self.food.is_available = False
        self.food.save(update_fields=["is_available"])
        response = self.client.post(
            reverse("cart:add", kwargs={"food_id": self.food.pk}),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(CartItem.objects.filter(cart=self.cart).exists())

    def test_guest_can_add_and_update_bag(self):
        self.client.logout()
        add_response = self.client.post(
            reverse("cart:add", kwargs={"food_id": self.food.pk}),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(add_response.status_code, 200)
        self.assertEqual(add_response.json()["item_count"], 1)

        page = self.client.get(reverse("cart:detail"))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, self.food.name)

        update_response = self.client.post(
            reverse("cart:update", kwargs={"item_id": self.food.pk}),
            {"action": "increase"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(update_response.status_code, 200)
        self.assertEqual(update_response.json()["quantity"], 2)
        self.assertEqual(update_response.json()["subtotal"], "105.00")

    def test_guest_bag_merges_into_account_on_signin(self):
        self.client.logout()
        self.client.post(
            reverse("cart:add", kwargs={"food_id": self.food.pk}),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        response = self.client.post(
            reverse("accounts:login"),
            {
                "signin-identifier": self.user.email,
                "signin-password": "Secure!Pass2026",
            },
        )
        self.assertRedirects(response, reverse("menu:home"))
        self.assertEqual(
            CartItem.objects.get(cart=self.cart, food=self.food).quantity, 1
        )
        self.assertNotIn("guest_cart", self.client.session)

    def test_guest_can_remove_cart_item(self):
        self.client.logout()
        self.client.post(
            reverse("cart:add", kwargs={"food_id": self.food.pk}),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        response = self.client.post(
            reverse("cart:update", kwargs={"item_id": self.food.pk}),
            {"action": "remove"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["deleted"])
        self.assertEqual(response.json()["item_count"], 0)
        self.assertEqual(response.json()["subtotal"], "0.00")
        self.assertEqual(self.client.get(reverse("cart:detail")).context["items"], [])
