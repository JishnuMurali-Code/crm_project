from rest_framework.test import APITestCase
from crm_app.models import Product
from crm_app.tests.utils import create_user, get_access_token_for_user


class ProductApiTests(APITestCase):
    def setUp(self):
        self.admin = create_user(username="admin2", password="pass12345", is_staff=True)
        self.products_url = "/api/products/"

    def test_admin_can_create_product(self):
        token = get_access_token_for_user(self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        payload = {"name": "Test Product", "price": "100.00", "is_active": True}
        res = self.client.post(self.products_url, payload, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertTrue(Product.objects.filter(name="Test Product").exists())

    def test_admin_can_list_products(self):
        Product.objects.create(name="P1", price="10.00", is_active=True)

        token = get_access_token_for_user(self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        res = self.client.get(self.products_url)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(isinstance(res.data, list))