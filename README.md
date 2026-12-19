# Ooru — South Indian Food Delivery

A Django and SQLite food ordering application for breakfast, lunch, and dinner.

## Run locally

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Guests can browse, add dishes, and place cash-on-delivery orders without an account. Customers who sign in can save addresses and view order history. Public registration is disabled; use `/admin/` with a superuser account to create customer accounts and manage food, pricing, availability, orders, and offers.

Food images can be uploaded by an administrator. Seed catalog photos use Unsplash image URLs and need an internet connection; uploaded images are served from `media/` during development.

Cash on delivery is available. UPI and online payment choices are intentionally not offered at checkout until a payment provider is integrated.

Set `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, and `DJANGO_ALLOWED_HOSTS` before deployment. The default development key and settings are not production secrets.
