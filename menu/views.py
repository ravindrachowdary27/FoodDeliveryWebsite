from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import FoodCategory, FoodItem, Offer


def home(request):
    categories = FoodCategory.objects.filter(is_active=True)
    popular = FoodItem.objects.filter(is_available=True, is_popular=True).select_related(
        "category"
    )[:8]
    offers = Offer.objects.filter(is_active=True)[:2]
    return render(
        request,
        "menu/home.html",
        {"categories": categories, "popular": popular, "offers": offers},
    )


def catalog(request, category_name=None):
    items = FoodItem.objects.select_related("category").all()
    if category_name:
        category = get_object_or_404(FoodCategory, name=category_name, is_active=True)
        items = items.filter(category=category)
    else:
        category = None

    query = request.GET.get("q", "").strip()
    if query:
        items = items.filter(Q(name__icontains=query) | Q(description__icontains=query))
    selected_category = request.GET.get("category", "")
    if selected_category in dict(FoodCategory.CATEGORY_CHOICES):
        items = items.filter(category__name=selected_category)
    if request.GET.get("available") == "1":
        items = items.filter(is_available=True)
    if request.GET.get("popular") == "1":
        items = items.filter(is_popular=True)
    sort = request.GET.get("sort", "")
    if sort in {"price", "-price", "name", "-rating"}:
        items = items.order_by(sort)
    return render(
        request,
        "menu/catalog.html",
        {
            "items": items,
            "categories": FoodCategory.objects.filter(is_active=True),
            "category": category,
            "query": query,
            "selected_category": selected_category or (category.name if category else ""),
            "sort": sort,
            "available_only": request.GET.get("available") == "1",
            "popular_only": request.GET.get("popular") == "1",
        },
    )
