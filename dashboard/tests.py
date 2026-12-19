from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class StaffDashboardTests(TestCase):
    def test_customer_cannot_access_staff_dashboard(self):
        user = User.objects.create_user(
            username="customer@example.com",
            email="customer@example.com",
            password="Secure!Pass2026",
        )
        self.client.force_login(user)
        response = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response.url)

    def test_staff_can_view_sales_overview(self):
        staff = User.objects.create_user(
            username="staff",
            email="staff@example.com",
            password="Secure!Pass2026",
            is_staff=True,
        )
        self.client.force_login(staff)
        response = self.client.get(reverse("dashboard:overview"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Kitchen overview")
