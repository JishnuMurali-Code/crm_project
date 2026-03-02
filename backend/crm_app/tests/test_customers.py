from rest_framework.test import APITestCase
from crm_app.models import Customer
from crm_app.tests.utils import create_user, get_access_token_for_user


class CustomerApiTests(APITestCase):
    def setUp(self):
        # Create users (signals may auto-create Customer for each user)
        self.admin = create_user(
            username="admin1",
            password="pass12345",
            is_staff=True,
            email="admin1@example.com",
        )
        self.user = create_user(
            username="user1",
            password="pass12345",
            is_staff=False,
            email="user1@example.com",
        )

        # IMPORTANT:
        # Customer.user is OneToOne => cannot create twice.
        # Your signals may already create a Customer when the User is created.
        # So use get_or_create (safe).
        self.customer, created = Customer.objects.get_or_create(
            user=self.user,
            defaults={
                "name": "User One",
                "email": "user1@example.com",
                "phone": "999",
            },
        )

        # If signal already created the Customer, update it to known values
        if not created:
            self.customer.name = "User One"
            self.customer.email = "user1@example.com"
            self.customer.phone = "999"
            self.customer.save()

        self.customers_url = "/api/customers/"

    def test_customers_list_requires_admin(self):
        token = get_access_token_for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        res = self.client.get(self.customers_url)
        self.assertIn(res.status_code, [401, 403])  # depends on your permission settings

    def test_admin_can_list_customers(self):
        token = get_access_token_for_user(self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        res = self.client.get(self.customers_url)
        self.assertEqual(res.status_code, 200)

        # DRF may return list or paginated dict depending on settings
        if isinstance(res.data, dict) and "results" in res.data:
            self.assertTrue(isinstance(res.data["results"], list))
        else:
            self.assertTrue(isinstance(res.data, list))

    def test_admin_can_toggle_premium(self):
        token = get_access_token_for_user(self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        url = f"/api/customers/{self.customer.id}/"
        res = self.client.patch(url, {"is_premium": True}, format="json")
        self.assertIn(res.status_code, [200, 204])  # some APIs return 204 for PATCH

        self.customer.refresh_from_db()
        self.assertTrue(self.customer.is_premium)