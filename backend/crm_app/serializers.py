from rest_framework import serializers
from django.contrib.auth.models import User
from django.db import transaction

from .models import (
    Customer,
    Product,
    Order,
    OrderItem,
    Cart,
    CartItem,
    Ticket,
)

# CUSTOMER

class CustomerSerializer(serializers.ModelSerializer):
    user_username = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(read_only=True)
    has_purchased = serializers.BooleanField(read_only=True)
    is_premium = serializers.BooleanField(required=False)

    class Meta:
        model = Customer
        fields = [
            "id",
            "user",
            "user_username",
            "customer_code",
            "name",
            "email",
            "phone",
            "address",
            "pincode",
            "created_at",
            "has_purchased",
            "is_premium",
        ]
        read_only_fields = ["user", "user_username", "customer_code"]

    def get_user_username(self, obj):
        return obj.user.username if obj.user else None

# PRODUCT

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = "__all__"

# ORDER ITEM 

class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product",
            "product_name",
            "quantity",
            "price",
            "total_price",
        ]

    def get_total_price(self, obj):
        return obj.total_price

# ORDER

class OrderSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.name", read_only=True)
    customer_code = serializers.IntegerField(source="customer.customer_code", read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)
    total_amount = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "order_id",
            "customer",
            "customer_name",
            "customer_code",
            "status",
            "created_at",
            "address",
            "pincode",
            "items",
            "total_amount",
        ]
        read_only_fields = [
            "order_id",
            "created_at",
            "items",
            "total_amount",
        ]

    def get_total_amount(self, obj):
        return obj.total_amount
# CART ITEM

class CartItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_price = serializers.DecimalField(
        source="product.price",
        max_digits=10,
        decimal_places=2,
        read_only=True,
    )
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = [
            "id",
            "product",
            "product_name",
            "product_price",
            "quantity",
            "total_price",
        ]

    def get_total_price(self, obj):
        return obj.total_price

# CART

class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total_amount = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ["id", "user", "items", "total_amount"]
        read_only_fields = ["user"]

    def get_total_amount(self, obj):
        return obj.total_amount

# CHECKOUT

class CheckoutSerializer(serializers.Serializer):
    address = serializers.CharField()
    pincode = serializers.CharField()
    phone = serializers.CharField(required=False, allow_blank=True)

    def create(self, validated_data):
        request = self.context["request"]
        user = request.user

        safe_email = (user.email or "").strip()
        if not safe_email:
            safe_email = f"{user.username}_{user.id}@example.com"

        customer, _ = Customer.objects.get_or_create(
            user=user,
            defaults={
                "name": user.username,
                "email": safe_email,
                "phone": validated_data.get("phone", ""),
            },
        )

        customer.address = validated_data["address"]
        customer.pincode = validated_data["pincode"]
        if "phone" in validated_data:
            customer.phone = validated_data["phone"]
        customer.save()

        cart, _ = Cart.objects.get_or_create(user=user)
        cart_items = cart.items.select_related("product")

        if not cart_items.exists():
            raise serializers.ValidationError("Cart is empty")

        with transaction.atomic():
            order = Order.objects.create(
                customer=customer,
                address=customer.address,
                pincode=customer.pincode,
            )

            for item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    price=item.product.price,
                )

            cart_items.delete()

        return order

# USER REGISTER

class UserRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = ("username", "email", "password")

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username already exists")
        return value

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

# USER LOGIN
class UserLoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()



# USER ORDER HISTORY

class UserOrderItemHistorySerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product",
            "product_name",
            "quantity",
            "price",
            "total_price",
        ]

    def get_total_price(self, obj):
        return obj.price * obj.quantity


class UserOrderHistorySerializer(serializers.ModelSerializer):
    items = UserOrderItemHistorySerializer(many=True, read_only=True)
    total_amount = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ["order_id", "status", "created_at", "total_amount", "items"]

    def get_total_amount(self, obj):
        return obj.total_amount

# TICKETS

class TicketCreateSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Ticket
        fields = ["id", "category", "subject", "message"]
        read_only_fields = ["id"]


class TicketUserListSerializer(serializers.ModelSerializer):
    customer_code = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = [
            "id",
            "customer_code",
            "category",
            "subject",
            "message",
            "status",
            "created_at",
            "updated_at",
        ]

    def get_customer_code(self, obj):
        return obj.customer.customer_code if obj.customer and obj.customer.customer_code else None


class TicketAdminListSerializer(serializers.ModelSerializer):
    customer_name = serializers.SerializerMethodField()
    customer_code = serializers.SerializerMethodField()
    username = serializers.CharField(source="user.username", read_only=True)
    user_id = serializers.IntegerField(source="user.id", read_only=True)

    class Meta:
        model = Ticket
        fields = [
            "id",
            "user_id",
            "username",
            "customer_name",
            "customer_code",
            "category",
            "subject",
            "message",
            "status",
            "created_at",
            "updated_at",
        ]

    def get_customer_name(self, obj):
        return obj.customer.name if obj.customer else None

    def get_customer_code(self, obj):
        return obj.customer.customer_code if obj.customer and obj.customer.customer_code else None


class TicketStatusUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = ["status"]
