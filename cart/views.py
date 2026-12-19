from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from menu.models import FoodItem

from .services import (
    MAX_QUANTITY,
    SESSION_CART_KEY,
    get_guest_cart,
    session_cart_quantities,
)
from .models import Cart, CartItem


def get_cart(user):
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


def detail(request):
    if request.user.is_authenticated:
        cart = get_cart(request.user)
        items = cart.items.select_related("food", "food__category")
    else:
        cart = get_guest_cart(request.session)
        items = cart.items
    return render(request, "cart/detail.html", {"cart": cart, "items": items})


@require_POST
def add(request, food_id):
    food = get_object_or_404(FoodItem, pk=food_id, is_available=True)
    if not request.user.is_authenticated:
        quantities = session_cart_quantities(request.session)
        quantities[food.pk] = min(MAX_QUANTITY, quantities.get(food.pk, 0) + 1)
        request.session[SESSION_CART_KEY] = {
            str(key): value for key, value in quantities.items()
        }
        request.session.modified = True
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse(
                {
                    "food": food.name,
                    "item_count": sum(quantities.values()),
                }
            )
        messages.success(request, f"{food.name} added to your bag.")
        next_url = request.POST.get("next", "")
        if url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)
        return redirect("cart:detail")

    cart = get_cart(request.user)
    with transaction.atomic():
        item, created = CartItem.objects.select_for_update().get_or_create(
            cart=cart, food=food, defaults={"quantity": 1}
        )
        if not created:
            item.quantity += 1
            item.save(update_fields=["quantity"])
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse(
            {
                "food": food.name,
                "item_count": cart.item_count,
            }
        )
    messages.success(request, f"{food.name} added to your bag.")
    next_url = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect("cart:detail")


@require_POST
def update(request, item_id):
    if not request.user.is_authenticated:
        return update_guest_cart(request, item_id)

    cart = get_cart(request.user)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    action = request.POST.get("action")
    if action == "increase":
        if not item.food.is_available:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse(
                    {"error": f"{item.food.name} is currently unavailable."}, status=409
                )
            messages.error(request, f"{item.food.name} is currently unavailable.")
        elif item.quantity < 99:
            item.quantity += 1
            item.save(update_fields=["quantity"])
    elif action == "decrease":
        if item.quantity <= 1:
            item.delete()
        else:
            item.quantity -= 1
            item.save(update_fields=["quantity"])
    elif action == "remove":
        item.delete()
    else:
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"error": "That cart action isn't supported."}, status=400)
        messages.error(request, "That cart action isn't supported.")
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        deleted = item.pk is None
        return JsonResponse(
            {
                "quantity": 0 if deleted else item.quantity,
                "line_total": "0.00" if deleted else str(item.line_total),
                "deleted": deleted,
                "subtotal": str(cart.subtotal),
                "item_count": cart.item_count,
            }
        )
    return redirect("cart:detail")


def update_guest_cart(request, food_id):
    quantities = session_cart_quantities(request.session)
    if food_id not in quantities:
        return JsonResponse({"error": "That dish is no longer in your bag."}, status=404)
    item = get_object_or_404(FoodItem, pk=food_id)
    action = request.POST.get("action")
    if action == "increase":
        if not item.is_available:
            return JsonResponse(
                {"error": f"{item.name} is currently unavailable."}, status=409
            )
        quantities[food_id] = min(MAX_QUANTITY, quantities[food_id] + 1)
    elif action == "decrease":
        if quantities[food_id] <= 1:
            del quantities[food_id]
        else:
            quantities[food_id] -= 1
    elif action == "remove":
        del quantities[food_id]
    else:
        return JsonResponse({"error": "That cart action isn't supported."}, status=400)

    request.session[SESSION_CART_KEY] = {
        str(key): value for key, value in quantities.items()
    }
    request.session.modified = True
    remaining = get_guest_cart(request.session)
    line = next((entry for entry in remaining.items if entry.food.pk == food_id), None)
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse(
            {
                "quantity": line.quantity if line else 0,
                "line_total": str(line.line_total) if line else "0.00",
                "deleted": line is None,
                "subtotal": str(remaining.subtotal),
                "item_count": remaining.item_count,
            }
        )
    return redirect("cart:detail")
