from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import CustomerProfile
from cart.models import Cart, CartItem
from menu.models import FoodCategory, FoodItem, Offer
from orders.models import Order

User = get_user_model()


class OrderingFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="customer@example.com",
            email="customer@example.com",
            password="Strong!Password2026",
        )
        CustomerProfile.objects.create(
            user=self.user, full_name="Meera Iyer", phone="9876543210"
        )
        category, _ = FoodCategory.objects.get_or_create(name=FoodCategory.BREAKFAST)
        self.food = FoodItem.objects.create(
            category=category,
            name="Test Dosa",
            description="Crisp dosa with potato masala.",
            price=Decimal("70.00"),
            is_available=True,
        )
        self.cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=self.cart, food=self.food, quantity=2)
        self.client.force_login(self.user)

    def test_customer_pages_render(self):
        routes = [
            reverse("menu:home"),
            reverse("menu:catalog"),
            reverse("menu:category", kwargs={"category_name": "breakfast"}),
            reverse("cart:detail"),
            reverse("orders:checkout"),
            reverse("orders:history"),
            reverse("accounts:profile"),
        ]
        for route in routes:
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 200)

    def place_order(self, **overrides):
        data = {
            "recipient_name": "Meera Iyer",
            "phone": "9876543210",
            "address_line": "12 Green Street",
            "city": "Bengaluru",
            "pin_code": "560038",
            "payment_method": "cod",
            "save_address": "",
            "price": "1.00",
            "total": "1.00",
        }
        data.update(overrides)
        return self.client.post(
            reverse("orders:checkout"),
            data,
        )

    def test_checkout_uses_database_price_and_saves_snapshot(self):
        response = self.place_order()
        order = Order.objects.get(user=self.user)
        order_item = order.items.get()
        self.assertRedirects(
            response, reverse("orders:confirmation", kwargs={"order_id": order.pk})
        )
        self.assertEqual(order.subtotal, Decimal("140.00"))
        self.assertEqual(order.delivery_charge, Decimal("35.00"))
        self.assertEqual(order.total, Decimal("175.00"))
        self.assertEqual(order_item.unit_price, Decimal("70.00"))
        self.assertFalse(self.cart.items.exists())
        self.food.price = Decimal("99.00")
        self.food.save()
        order_item.refresh_from_db()
        self.assertEqual(order_item.unit_price, Decimal("70.00"))

    def test_offer_is_previewed_and_applied_from_database(self):
        Offer.objects.create(
            title="A little treat",
            code="TEST10",
            description="Ten percent off.",
            discount_percent=10,
            minimum_order=Decimal("100.00"),
            is_active=True,
        )
        response = self.place_order(offer_code="test10", apply_offer="1")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["discount"], Decimal("14.00"))
        self.assertFalse(Order.objects.exists())

        self.place_order(offer_code="test10")
        order = Order.objects.get(user=self.user)
        self.assertEqual(order.discount, Decimal("14.00"))
        self.assertEqual(order.total, Decimal("161.00"))

    def test_unavailable_food_cannot_be_ordered(self):
        self.food.is_available = False
        self.food.save(update_fields=["is_available"])
        response = self.place_order()
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Order.objects.exists())
        self.assertTrue(self.cart.items.exists())

    def test_guest_can_checkout_and_track_order_in_same_session(self):
        self.client.logout()
        self.client.post(
            reverse("cart:add", kwargs={"food_id": self.food.pk}),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        checkout_page = self.client.get(reverse("orders:checkout"))
        self.assertEqual(checkout_page.status_code, 200)
        self.assertContains(checkout_page, "Delivery details")

        response = self.client.post(
            reverse("orders:checkout"),
            {
                "recipient_name": "Meera Iyer",
                "phone": "9876543210",
                "address_line": "12 Green Street",
                "city": "Bengaluru",
                "pin_code": "560038",
            },
        )
        order = Order.objects.get()
        confirmation_url = reverse(
            "orders:confirmation", kwargs={"order_id": order.pk}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], confirmation_url)
        confirmation = self.client.get(confirmation_url)
        self.assertContains(confirmation, "Order placed successfully")
        self.assertContains(confirmation, str(order.pk)[:8].upper())
        self.assertIsNone(order.user)
        self.assertEqual(order.payment_method, Order.PaymentMethod.COD)
        self.assertEqual(order.subtotal, Decimal("70.00"))
        self.assertEqual(order.total, Decimal("105.00"))
        self.assertNotIn("guest_cart", self.client.session)
        self.assertEqual(
            self.client.get(
                reverse("orders:tracking", kwargs={"order_id": order.pk})
            ).status_code,
            200,
        )
        self.assertEqual(
            Client()
            .get(reverse("orders:tracking", kwargs={"order_id": order.pk}))
            .status_code,
            404,
        )

    def test_guest_checkout_explains_missing_delivery_details(self):
        self.client.logout()
        self.client.post(
            reverse("cart:add", kwargs={"food_id": self.food.pk}),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        response = self.client.post(
            reverse("orders:checkout"),
            {"payment_method": "cod"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please check your delivery details")
        self.assertContains(response, "Name: This field is required.")
        self.assertFalse(Order.objects.exists())
        self.assertIn("guest_cart", self.client.session)

    def test_guest_checkout_renders_cash_on_delivery_as_default(self):
        self.client.logout()
        self.client.post(
            reverse("cart:add", kwargs={"food_id": self.food.pk}),
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        response = self.client.get(reverse("orders:checkout"))
        self.assertContains(
            response,
            '<input type="hidden" name="payment_method" value="cod"',
            html=False,
        )

    def test_customer_cannot_view_another_customers_order(self):
        self.place_order()
        order = Order.objects.get(user=self.user)
        other_user = User.objects.create_user(
            username="other@example.com",
            email="other@example.com",
            password="Strong!Password2026",
        )
        self.client.force_login(other_user)
        response = self.client.get(
            reverse("orders:tracking", kwargs={"order_id": order.pk})
        )
        self.assertEqual(response.status_code, 404)
