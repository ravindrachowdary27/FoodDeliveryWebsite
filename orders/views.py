from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import DeliveryAddress, phone_validator
from cart.models import Cart
from cart.services import SESSION_CART_KEY, get_guest_cart
from menu.models import Offer

from .models import Order, OrderItem

DELIVERY_CHARGE = Decimal("35.00")
FREE_DELIVERY_THRESHOLD = Decimal("500.00")


class CheckoutForm(forms.Form):
    recipient_name = forms.CharField(max_length=120, label="Name")
    phone = forms.CharField(max_length=10, label="Mobile number")
    address_line = forms.CharField(max_length=240, label="Delivery address")
    city = forms.CharField(max_length=80)
    pin_code = forms.CharField(max_length=6, label="PIN code")
    instructions = forms.CharField(max_length=240, required=False, label="Delivery instructions")
    offer_code = forms.CharField(max_length=24, required=False, label="Offer code")
    payment_method = forms.ChoiceField(
        choices=[(Order.PaymentMethod.COD, "Cash on delivery")],
        required=False,
        widget=forms.HiddenInput,
        initial=Order.PaymentMethod.COD,
    )
    save_address = forms.BooleanField(required=False, initial=True)

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        phone_validator(phone)
        return phone

    def clean_pin_code(self):
        pin = self.cleaned_data["pin_code"]
        if not pin.isdigit() or len(pin) != 6:
            raise forms.ValidationError("Enter a valid 6-digit PIN code.")
        return pin

    def clean_offer_code(self):
        return self.cleaned_data["offer_code"].strip().upper()

    def clean_payment_method(self):
        return self.cleaned_data["payment_method"] or Order.PaymentMethod.COD


def checkout(request):
    authenticated = request.user.is_authenticated
    cart = (
        Cart.objects.filter(user=request.user).first()
        if authenticated
        else get_guest_cart(request.session)
    )
    cart_items = (
        list(cart.items.select_related("food"))
        if authenticated and cart
        else list(cart.items) if cart else []
    )
    if not cart_items:
        messages.info(request, "Your bag is waiting for something delicious.")
        return redirect("menu:catalog")

    initial = {}
    if authenticated:
        profile = getattr(request.user, "profile", None)
        if profile:
            initial = {
                "recipient_name": profile.full_name,
                "phone": profile.phone,
            }
        default_address = request.user.addresses.filter(is_default=True).first()
        if default_address:
            initial.update(
                {
                    "recipient_name": default_address.recipient_name,
                    "phone": default_address.phone,
                    "address_line": default_address.address_line,
                    "city": default_address.city,
                    "pin_code": default_address.pin_code,
                    "instructions": default_address.instructions,
                }
            )
    form = CheckoutForm(request.POST or None, initial=initial)

    if request.method == "POST" and form.is_valid():
        if request.POST.get("apply_offer"):
            subtotal = cart.subtotal
            offer = None
            discount = Decimal("0.00")
            code = form.cleaned_data["offer_code"]
            now = timezone.now()
            if code:
                offer = Offer.objects.filter(code__iexact=code, is_active=True).first()
            if (
                offer
                and (not offer.starts_at or offer.starts_at <= now)
                and (not offer.ends_at or offer.ends_at >= now)
                and subtotal >= offer.minimum_order
            ):
                discount = (subtotal * offer.discount_percent / 100).quantize(
                    Decimal("0.01")
                )
                messages.success(request, f"Offer {offer.code} applied.")
            else:
                form.add_error("offer_code", "That offer is invalid or your order doesn't meet its minimum.")
            delivery_charge = (
                Decimal("0.00") if subtotal >= FREE_DELIVERY_THRESHOLD else DELIVERY_CHARGE
            )
            return render(
                request,
                "orders/checkout.html",
                {
                    "form": form,
                    "items": cart_items,
                    "subtotal": subtotal,
                    "delivery_charge": delivery_charge,
                    "discount": discount,
                    "total": subtotal + delivery_charge - discount,
                    "free_delivery_threshold": FREE_DELIVERY_THRESHOLD,
                    "allow_save_address": authenticated,
                },
            )
        with transaction.atomic():
            locked_cart = None
            if authenticated:
                locked_cart = Cart.objects.select_for_update().get(pk=cart.pk)
                cart_items = list(
                    locked_cart.items.select_for_update()
                    .select_related("food")
                    .order_by("pk")
                )
            else:
                cart_items = get_guest_cart(request.session).items
            unavailable = [item.food.name for item in cart_items if not item.food.is_available]
            if unavailable:
                form.add_error(
                    None,
                    "These items are no longer available: " + ", ".join(unavailable),
                )
            else:
                subtotal = sum(
                    (item.food.price * item.quantity for item in cart_items),
                    start=Decimal("0.00"),
                )
                offer = None
                discount = Decimal("0.00")
                offer_code = form.cleaned_data["offer_code"]
                if offer_code:
                    now = timezone.now()
                    offer = Offer.objects.filter(code__iexact=offer_code, is_active=True).first()
                    if (
                        offer
                        and (not offer.starts_at or offer.starts_at <= now)
                        and (not offer.ends_at or offer.ends_at >= now)
                        and subtotal >= offer.minimum_order
                    ):
                        discount = (subtotal * offer.discount_percent / 100).quantize(
                            Decimal("0.01")
                        )
                    else:
                        form.add_error("offer_code", "That offer is invalid or your order doesn't meet its minimum.")
                if not form.errors:
                    delivery_charge = (
                        Decimal("0.00")
                        if subtotal >= FREE_DELIVERY_THRESHOLD
                        else DELIVERY_CHARGE
                    )
                    values = form.cleaned_data
                    address = None
                    if authenticated and values["save_address"]:
                        address, _ = DeliveryAddress.objects.get_or_create(
                            user=request.user,
                            label="Checkout",
                            address_line=values["address_line"],
                            pin_code=values["pin_code"],
                            defaults={
                                "recipient_name": values["recipient_name"],
                                "phone": values["phone"],
                                "city": values["city"],
                                "instructions": values["instructions"],
                            },
                        )
                    order = Order.objects.create(
                        user=request.user if authenticated else None,
                        address=address,
                        recipient_name=values["recipient_name"],
                        phone=values["phone"],
                        address_line=values["address_line"],
                        city=values["city"],
                        pin_code=values["pin_code"],
                        instructions=values["instructions"],
                        payment_method=values["payment_method"],
                        subtotal=subtotal,
                        delivery_charge=delivery_charge,
                        discount=discount,
                        total=subtotal + delivery_charge - discount,
                        offer=offer,
                    )
                    OrderItem.objects.bulk_create(
                        [
                            OrderItem(
                                order=order,
                                food=item.food,
                                food_name=item.food.name,
                                unit_price=item.food.price,
                                quantity=item.quantity,
                            )
                            for item in cart_items
                        ]
                    )
                    if authenticated:
                        locked_cart.items.all().delete()
                    else:
                        request.session.pop(SESSION_CART_KEY, None)
                        guest_orders = request.session.get("guest_order_ids", [])
                        if not isinstance(guest_orders, list):
                            guest_orders = []
                        guest_orders.append(str(order.pk))
                        request.session["guest_order_ids"] = guest_orders[-20:]
                    messages.success(
                        request,
                        f"Order placed successfully! Your order number is "
                        f"#{str(order.pk)[:8].upper()}.",
                    )
                    return redirect("orders:confirmation", order_id=order.pk)

    if authenticated:
        cart_items = list(cart.items.select_related("food"))
    else:
        cart_items = get_guest_cart(request.session).items
    subtotal = cart.subtotal
    delivery_charge = (
        Decimal("0.00") if subtotal >= FREE_DELIVERY_THRESHOLD else DELIVERY_CHARGE
    )
    discount = Decimal("0.00")
    if form.is_bound and form.is_valid() and form.cleaned_data.get("offer_code"):
        offer = Offer.objects.filter(
            code__iexact=form.cleaned_data["offer_code"], is_active=True
        ).first()
        now = timezone.now()
        if (
            offer
            and (not offer.starts_at or offer.starts_at <= now)
            and (not offer.ends_at or offer.ends_at >= now)
            and subtotal >= offer.minimum_order
        ):
            discount = (subtotal * offer.discount_percent / 100).quantize(Decimal("0.01"))
    return render(
        request,
        "orders/checkout.html",
        {
            "form": form,
            "items": cart_items,
            "subtotal": subtotal,
            "delivery_charge": delivery_charge,
            "discount": discount,
            "total": subtotal + delivery_charge - discount,
            "free_delivery_threshold": FREE_DELIVERY_THRESHOLD,
            "allow_save_address": authenticated,
        },
    )


def customer_order(request, order_id):
    order = get_object_or_404(
        Order.objects.prefetch_related("items"), pk=order_id
    )
    owned_by_user = (
        request.user.is_authenticated and order.user_id == request.user.pk
    )
    guest_order_ids = request.session.get("guest_order_ids", [])
    owned_by_session = (
        isinstance(guest_order_ids, list) and str(order.pk) in guest_order_ids
    )
    if not owned_by_user and not owned_by_session:
        raise Http404
    return order


def confirmation(request, order_id):
    order = customer_order(request, order_id)
    return render(request, "orders/confirmation.html", {"order": order})


@login_required
def history(request):
    orders = request.user.orders.prefetch_related("items").all()
    return render(request, "orders/history.html", {"orders": orders})


def tracking(request, order_id):
    order = customer_order(request, order_id)
    steps = [
        Order.Status.PLACED,
        Order.Status.CONFIRMED,
        Order.Status.PREPARING,
        Order.Status.OUT_FOR_DELIVERY,
        Order.Status.DELIVERED,
    ]
    current_index = steps.index(order.status) if order.status in steps else -1
    return render(
        request,
        "orders/tracking.html",
        {"order": order, "steps": steps, "current_index": current_index},
    )
