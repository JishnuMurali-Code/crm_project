from django.db import models
from django.contrib.auth.models import User
from django.db.models import Q
import uuid
from decimal import Decimal



# CUSTOMER

class Customer(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="customer_profile",
    )

    customer_code = models.PositiveIntegerField(
        unique=True,
        null=True,
        blank=True,
        db_index=True,
        help_text="Public user id starting from 1000",
    )

    name = models.CharField(max_length=100)


    email = models.EmailField(null=True, blank=True)

    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    pincode = models.CharField(max_length=10, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    has_purchased = models.BooleanField(default=False, db_index=True)
    is_premium = models.BooleanField(default=False, db_index=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["email"],
                condition=Q(email__isnull=False),
                name="unique_customer_email_when_not_null",
            )
        ]

    def __str__(self):
        code = self.customer_code if self.customer_code is not None else "NA"
        return f"{self.name} ({code})"

    def save(self, *args, **kwargs):
        if self.customer_code is None:
            last = (
                Customer.objects.exclude(customer_code__isnull=True)
                .order_by("-customer_code")
                .first()
            )
            self.customer_code = (last.customer_code + 1) if last else 1000
        super().save(*args, **kwargs)

# PRODUCT

class Product(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

# ORDER

class Order(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("shipped", "Shipped"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    )

    order_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="orders",
    )

    address = models.TextField(blank=True)
    pincode = models.CharField(max_length=10, blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
        db_index=True,
    )

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        return f"Order {self.order_id}"

    @property
    def total_amount(self):
        return sum((item.total_price for item in self.items.all()), Decimal("0.00"))

# ORDER ITEM

class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        related_name="items",
        on_delete=models.CASCADE,
    )

    product = models.ForeignKey(Product, on_delete=models.PROTECT)

    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.product.name} × {self.quantity}"

    @property
    def total_price(self):
        return self.price * self.quantity

# REVIEW

class Review(models.Model):
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, related_name="reviews"
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="reviews"
    )
    order = models.ForeignKey(
        Order,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviews",
    )

    review_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Review by {self.customer} on {self.product}"

# TICKET

class Ticket(models.Model):
    STATUS_CHOICES = (
        ("open", "Open"),
        ("in_progress", "In Progress"),
        ("resolved", "Resolved"),
        ("closed", "Closed"),
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="tickets",
        db_index=True,
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tickets",
    )

    category = models.CharField(
        max_length=50,
        blank=True,
        default="general",
        help_text="ex: product, delivery, payment, site, general",
        db_index=True,
    )

    subject = models.CharField(max_length=120, blank=True, default="")
    message = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="open",
        db_index=True,
    )

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        code = (
            self.customer.customer_code
            if self.customer and self.customer.customer_code
            else "NA"
        )
        return f"Ticket #{self.id} ({self.user.username}/{code}) - {self.status}"

# CART

class Cart(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="cart",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Cart of {self.user.username}"

    @property
    def total_amount(self):
        return sum((item.total_price for item in self.items.all()), Decimal("0.00"))

# CART ITEM

class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart,
        related_name="items",
        on_delete=models.CASCADE,
    )

    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ("cart", "product")

    def __str__(self):
        return f"{self.product.name} × {self.quantity}"

    @property
    def total_price(self):
        return self.product.price * self.quantity
