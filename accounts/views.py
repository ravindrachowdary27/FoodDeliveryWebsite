from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from cart.services import merge_guest_cart

from .forms import DeliveryAddressForm, ProfileForm, SignInForm
from .models import CustomerProfile, DeliveryAddress


def access(request):
    if request.user.is_authenticated:
        return redirect("menu:home")
    signin_form = SignInForm(prefix="signin")
    if request.method == "POST":
        signin_form = SignInForm(request.POST, prefix="signin")
        if signin_form.is_valid():
            identifier = signin_form.cleaned_data["identifier"].strip()
            if "@" in identifier:
                user_record = get_user_model().objects.filter(
                    email__iexact=identifier
                ).first()
                identifier = user_record.username if user_record else identifier
            user = authenticate(
                request,
                username=identifier,
                password=signin_form.cleaned_data["password"],
            )
            if user:
                login(request, user)
                merge_guest_cart(request, user)
                next_url = request.GET.get("next", "")
                if url_has_allowed_host_and_scheme(
                    next_url,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
                ):
                    return redirect(next_url)
                return redirect("menu:home")
            signin_form.add_error(None, "We couldn't sign you in with those details.")
    return render(
        request,
        "accounts/access.html",
        {"signin_form": signin_form},
    )


@login_required
def sign_out(request):
    if request.method != "POST":
        return redirect("menu:home")
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect("accounts:login")


@login_required
def profile(request):
    profile, _ = CustomerProfile.objects.get_or_create(
        user=request.user,
        defaults={
            "full_name": request.user.get_full_name() or request.user.username,
            "phone": "",
        },
    )
    form = ProfileForm(request.POST or None, instance=profile, user=request.user)
    address_form = DeliveryAddressForm()
    if request.method == "POST" and request.POST.get("form_type") == "profile":
        form = ProfileForm(request.POST, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your account details have been updated.")
            return redirect("accounts:profile")
    return render(
        request,
        "accounts/profile.html",
        {
            "profile": profile,
            "form": form,
            "address_form": address_form,
            "addresses": request.user.addresses.all(),
            "orders": request.user.orders.all()[:5],
        },
    )


@login_required
def add_address(request):
    if request.method == "POST":
        form = DeliveryAddressForm(request.POST)
        if form.is_valid():
            address = form.save(commit=False)
            address.user = request.user
            if address.is_default:
                request.user.addresses.update(is_default=False)
            try:
                address.save()
            except IntegrityError:
                form.add_error(None, "This address has already been saved.")
            else:
                messages.success(request, "Delivery address saved.")
                return redirect("accounts:profile")
        return render(
            request,
            "accounts/profile.html",
            {
                "profile": request.user.profile,
                "form": ProfileForm(instance=request.user.profile, user=request.user),
                "address_form": form,
                "addresses": request.user.addresses.all(),
                "orders": request.user.orders.all()[:5],
            },
        )
    return redirect("accounts:profile")


@login_required
def delete_address(request, address_id):
    if request.method == "POST":
        get_object_or_404(DeliveryAddress, pk=address_id, user=request.user).delete()
        messages.success(request, "Delivery address removed.")
    return redirect("accounts:profile")
