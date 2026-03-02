from rest_framework.test import APITestCase
from django.urls import reverse
from django.contrib.auth.models import User


class AuthTests(APITestCase):
    def test_user_register_creates_user_and_customer_profile(self):
        url = "/api/user/register/"
        payload = {"username": "newuser", "email": "newuser@example.com", "password": "pass12345"}
        res = self.client.post(url, payload, format="json")

        self.assertEqual(res.status_code, 201)
        self.assertTrue(User.objects.filter(username="newuser").exists())
        self.assertIn("customer_code", res.data)

    def test_user_login_returns_tokens_and_customer_code(self):
        # create user first
        User.objects.create_user(username="abc", password="pass12345", email="abc@example.com")

        url = "/api/user/login/"
        res = self.client.post(url, {"username": "abc", "password": "pass12345"}, format="json")

        self.assertEqual(res.status_code, 200)
        self.assertIn("access", res.data)
        self.assertIn("refresh", res.data)
        self.assertIn("customer_code", res.data)