from .services import session_cart_quantities


def cart_summary(request):
    count = 0
    if request.user.is_authenticated:
        cart = getattr(request.user, "cart", None)
        if cart:
            count = cart.item_count
    else:
        count = sum(session_cart_quantities(request.session).values())
    return {"cart_item_count": count}
