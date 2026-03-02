from rest_framework.test import APITestCase
from crm_app.models import Customer, Product, Order, OrderItem
from crm_app.tests.utils import create_user, get_access_token_for_user


class OrderApiTests(APITestCase):
    def setUp(self):
        self.admin = create_user(username="admin3", password="pass12345", is_staff=True)
        self.user = create_user(username="u2", password="pass12345", is_staff=False)

        # IMPORTANT:
        # Customer.user is OneToOneField and your signals may already create it.
        self.customer, created = Customer.objects.get_or_create(
            user=self.user,
            defaults={"name": "U2", "email": "u2@example.com", "phone": "999"},
        )
        if not created:
            self.customer.name = "U2"
            self.customer.email = "u2@example.com"
            self.customer.phone = "999"
            self.customer.save()

        self.product = Product.objects.create(name="Prod", price="50.00", is_active=True)

        self.order = Order.objects.create(customer=self.customer, address="Addr", pincode="123456")
        OrderItem.objects.create(order=self.order, product=self.product, quantity=2, price=self.product.price)

        self.orders_url = "/api/orders/"

    def test_admin_can_list_orders(self):
        token = get_access_token_for_user(self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        res = self.client.get(self.orders_url)
        self.assertEqual(res.status_code, 200)

        # DRF may return list OR paginated dict with "results"
        if isinstance(res.data, dict) and "results" in res.data:
            items = res.data["results"]
        else:
            items = res.data

        self.assertTrue(isinstance(items, list))
        self.assertGreaterEqual(len(items), 1)