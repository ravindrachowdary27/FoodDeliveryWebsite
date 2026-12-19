from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class AccountFlowTests(TestCase):
    def test_signin_page_only_offers_signin_and_rejects_registration_posts(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "flow": "signup",
                "signup-full_name": "Asha Rao",
                "signup-email": "asha@example.com",
                "signup-phone": "9876543210",
                "signup-password": "Asha!Food2026Secure",
                "signup-confirm_password": "Asha!Food2026Secure",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sign in")
        self.assertNotContains(response, "Create account")
        self.assertFalse(User.objects.filter(email="asha@example.com").exists())

    def test_login_rejects_external_next_url(self):
        user = User.objects.create_user(
            username="asha@example.com",
            email="asha@example.com",
            password="Secure!Pass2026",
        )
        response = self.client.post(
            f"{reverse('accounts:login')}?next=https://example.invalid/",
            {
                "flow": "signin",
                "signin-identifier": user.email,
                "signin-password": "Secure!Pass2026",
            },
        )
        self.assertRedirects(response, reverse("menu:home"))
