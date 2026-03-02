from rest_framework.test import APITestCase
from crm_app.models import Customer, Ticket
from crm_app.tests.utils import create_user, get_access_token_for_user


class TicketApiTests(APITestCase):
    def setUp(self):
        self.admin = create_user(username="admin4", password="pass12345", is_staff=True)
        self.user = create_user(username="userT", password="pass12345", is_staff=False)

        # IMPORTANT:
        # Customer.user is OneToOneField, and your signals may already create Customer
        # when User is created. So avoid Customer.objects.create(...) here.
        self.customer, created = Customer.objects.get_or_create(
            user=self.user,
            defaults={
                "name": "userT",
                "email": "usert@example.com",
                "phone": "999",
            },
        )

        if not created:
            self.customer.name = "userT"
            self.customer.email = "usert@example.com"
            self.customer.phone = "999"
            self.customer.save()

        self.user_create_url = "/api/tickets/"
        self.user_list_url = "/api/tickets/my/"
        self.admin_list_url = "/api/admin/tickets/"

    def test_user_can_create_ticket(self):
        token = get_access_token_for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        payload = {"category": "delivery", "subject": "Late", "message": "My order is late"}
        res = self.client.post(self.user_create_url, payload, format="json")

        self.assertEqual(res.status_code, 201)
        self.assertTrue(Ticket.objects.filter(user=self.user, subject="Late").exists())

    def test_user_can_list_own_tickets(self):
        Ticket.objects.create(
            user=self.user,
            customer=self.customer,
            category="general",
            subject="S1",
            message="M1",
        )

        token = get_access_token_for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        res = self.client.get(self.user_list_url)
        self.assertEqual(res.status_code, 200)

        # DRF may return list OR paginated dict with "results"
        if isinstance(res.data, dict) and "results" in res.data:
            items = res.data["results"]
        else:
            items = res.data

        self.assertTrue(isinstance(items, list))
        self.assertGreaterEqual(len(items), 1)

    def test_admin_can_list_all_tickets(self):
        Ticket.objects.create(
            user=self.user,
            customer=self.customer,
            category="general",
            subject="S1",
            message="M1",
        )

        token = get_access_token_for_user(self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        res = self.client.get(self.admin_list_url)
        self.assertEqual(res.status_code, 200)

        if isinstance(res.data, dict) and "results" in res.data:
            items = res.data["results"]
        else:
            items = res.data

        self.assertTrue(isinstance(items, list))

    def test_admin_can_update_ticket_status(self):
        t = Ticket.objects.create(
            user=self.user,
            customer=self.customer,
            category="general",
            subject="S1",
            message="M1",
        )

        token = get_access_token_for_user(self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        url = f"/api/admin/tickets/{t.id}/status/"
        res = self.client.patch(url, {"status": "resolved"}, format="json")
        self.assertIn(res.status_code, [200, 204])  # some APIs return 204 for PATCH

        t.refresh_from_db()
        self.assertEqual(t.status, "resolved")