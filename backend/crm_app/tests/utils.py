from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
import uuid


def create_user(username="user1", password="pass12345", is_staff=False, email=None):
    """
    Create a Django user for tests.

    - If email is not provided, generate a unique email to avoid UNIQUE constraint errors
      (especially when Customer.email is unique and created via signals).
    - Also make username unique to avoid conflicts when the same test helper is called
      multiple times with default username.
    """
    unique_suffix = uuid.uuid4().hex[:8]

    if username == "user1":
        username = f"user_{unique_suffix}"

    if email is None:
        email = f"{username}_{unique_suffix}@example.com"

    user = User.objects.create_user(username=username, password=password, email=email)
    user.is_staff = is_staff
    user.save()
    return user


def get_access_token_for_user(user: User) -> str:
    refresh = RefreshToken.for_user(user)
    return str(refresh.access_token)