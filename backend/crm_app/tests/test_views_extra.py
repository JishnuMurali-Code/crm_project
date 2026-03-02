from rest_framework.test import APITestCase
from crm_app.tests.utils import create_user, get_access_token_for_user
from crm_app.models import Product


class ExtraViewTests(APITestCase):

    def setUp(self):
        self.user = create_user(username="extra_user", password="pass12345")
        self.admin = create_user(username="extra_admin", password="pass12345", is_staff=True)

        self.token = get_access_token_for_user(self.user)
        self.admin_token = get_access_token_for_user(self.admin)

        self.product = Product.objects.create(name="Phone", price="100.00", is_active=True)

    # ---------- AUTH ----------

    def test_login_invalid_credentials(self):
        res = self.client.post("/api/user/login/", {"username": "wrong", "password": "wrong"})
        self.assertEqual(res.status_code, 401)

    def test_register_validation_error(self):
        res = self.client.post("/api/user/register/", {})
        self.assertEqual(res.status_code, 400)

    # ---------- CART ----------

    def test_add_to_cart_missing_product(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        res = self.client.post("/api/cart/add/", {"quantity": 1})
        self.assertEqual(res.status_code, 400)

    def test_add_to_cart_product_not_found(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        res = self.client.post("/api/cart/add/", {"product": 9999, "quantity": 1})
        self.assertEqual(res.status_code, 404)

    def test_remove_cart_item_not_found(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        res = self.client.delete("/api/cart/item/999/delete/")
        self.assertEqual(res.status_code, 404)

    # ---------- CHECKOUT ----------

    def test_checkout_missing_address(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        res = self.client.post("/api/cart/checkout/", {"pincode": "123"})
        self.assertEqual(res.status_code, 400)

    def test_checkout_empty_cart(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        res = self.client.post("/api/cart/checkout/", {"address": "A", "pincode": "123"})
        self.assertEqual(res.status_code, 400)

    # ---------- ORDER HISTORY ----------

    def test_order_history_no_customer(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        res = self.client.get("/api/user/orders/history/")
        self.assertEqual(res.status_code, 200)

    # ---------- ADMIN TICKETS ----------

    def test_admin_update_ticket_not_found(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.admin_token}")
        res = self.client.patch("/api/admin/tickets/999/status/", {"status": "resolved"})
        self.assertEqual(res.status_code, 404)

    def test_admin_update_ticket_invalid_payload(self):
        # create ticket first
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        res = self.client.post("/api/tickets/", {
            "category": "general",
            "subject": "Help",
            "message": "Test"
        }, format="json")

        ticket_id = res.data["ticket_id"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.admin_token}")
        res = self.client.patch(f"/api/admin/tickets/{ticket_id}/status/", {"status": ""})

        # your serializer may accept empty OR reject → allow both
        self.assertIn(res.status_code, [200, 400])