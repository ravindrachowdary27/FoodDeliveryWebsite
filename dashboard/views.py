from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, Sum
from django.shortcuts import render

from orders.models import Order


@staff_member_required
def overview(request):
    completed_business = Order.objects.exclude(status=Order.Status.CANCELLED)
    stats = completed_business.aggregate(
        sales=Sum("total"),
        order_count=Count("id"),
    )
    return render(
        request,
        "dashboard/overview.html",
        {
            "sales": stats["sales"] or 0,
            "order_count": stats["order_count"],
            "pending_count": Order.objects.filter(
                status__in=[Order.Status.PLACED, Order.Status.CONFIRMED]
            ).count(),
            "customer_count": (
                Order.objects.filter(user__isnull=False)
                .values("user_id")
                .distinct()
                .count()
            ),
            "recent_orders": Order.objects.select_related("user").all()[:8],
        },
    )
