from decimal import Decimal

from django.db import transaction

from menu.models import FoodItem

from .models import Cart, CartItem

SESSION_CART_KEY = "guest_cart"
MAX_QUANTITY = 99


class GuestCartLine:
    def __init__(self, food, quantity):
        self.food = food
        self.quantity = quantity

    @property
    def id(self):
        return self.food.pk

    @property
    def line_total(self):
        return self.food.price * self.quantity


class GuestCart:
    def __init__(self, items):
        self.items = items

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items)

    @property
    def subtotal(self):
        return sum((item.line_total for item in self.items), start=Decimal("0.00"))


def session_cart_quantities(session):
    stored = session.get(SESSION_CART_KEY, {})
    if not isinstance(stored, dict):
        return {}
    quantities = {}
    for food_id, quantity in stored.items():
        try:
            food_id = int(food_id)
            quantity = int(quantity)
        except (TypeError, ValueError):
            continue
        if food_id > 0 and 1 <= quantity <= MAX_QUANTITY:
            quantities[food_id] = quantity
    return quantities


def get_guest_cart(session):
    quantities = session_cart_quantities(session)
    foods = FoodItem.objects.select_related("category").filter(pk__in=quantities)
    lines = [GuestCartLine(food, quantities[food.pk]) for food in foods]
    return GuestCart(lines)


def merge_guest_cart(request, user):
    quantities = session_cart_quantities(request.session)
    if not quantities:
        request.session.pop(SESSION_CART_KEY, None)
        return

    with transaction.atomic():
        cart, _ = Cart.objects.get_or_create(user=user)
        foods = FoodItem.objects.filter(pk__in=quantities, is_available=True)
        for food in foods:
            item, created = CartItem.objects.get_or_create(
                cart=cart, food=food, defaults={"quantity": quantities[food.pk]}
            )
            if not created:
                item.quantity = min(
                    MAX_QUANTITY, item.quantity + quantities[food.pk]
                )
                item.save(update_fields=["quantity"])

    request.session.pop(SESSION_CART_KEY, None)
