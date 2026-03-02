from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from django.contrib.auth import authenticate
from django.db import transaction

import logging

logger = logging.getLogger("crm_app")


from .models import (
    Customer,
    Product,
    Order,
    Cart,
    CartItem,
    OrderItem,
    Ticket,
)

from .serializers import (
    CustomerSerializer,
    ProductSerializer,
    OrderSerializer,
    CartSerializer,
    UserRegisterSerializer,
    UserLoginSerializer,
    UserOrderHistorySerializer,
    TicketCreateSerializer,
    TicketUserListSerializer,
    TicketAdminListSerializer,
    TicketStatusUpdateSerializer,
)


# ADMIN APIs


class CustomerViewSet(ModelViewSet):
    serializer_class = CustomerSerializer
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get_queryset(self):
        return Customer.objects.select_related("user").order_by("-id")


class ProductViewSet(ModelViewSet):
    queryset = Product.objects.all().order_by("-id")
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated, IsAdminUser]


class OrderViewSet(ModelViewSet):
    queryset = (
        Order.objects
        .select_related("customer", "customer__user")
        .prefetch_related("items", "items__product")
        .order_by("-created_at")
    )
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsAdminUser]



# HELPERS


def get_or_create_customer_for_user(user):
    
    customer = Customer.objects.filter(user=user).first()
    if customer:
        return customer

    safe_email = (user.email or "").strip()
    if not safe_email:
        safe_email = f"{user.username}_{user.id}@example.com"

    customer = Customer.objects.create(
        user=user,
        name=user.username,
        email=safe_email,
        phone="",
    )
    return customer



# USER AUTH


@api_view(["POST"])
@permission_classes([AllowAny])
def user_register(request):
    serializer = UserRegisterSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    user = serializer.save()

   
    customer = get_or_create_customer_for_user(user)

    return Response(
        {
            "message": "User registered successfully",
            "customer_code": customer.customer_code,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def user_login(request):
    serializer = UserLoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    user = authenticate(
        username=serializer.validated_data["username"],
        password=serializer.validated_data["password"],
    )

    if not user:
        return Response(
            {"error": "Invalid credentials"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    customer = get_or_create_customer_for_user(user)

    refresh = RefreshToken.for_user(user)

    return Response(
        {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user_id": user.id,
            "username": user.username,
            "email": user.email,
            "is_staff": user.is_staff,
            "customer_code": customer.customer_code,
        },
        status=status.HTTP_200_OK,
    )


# USER PRODUCTS


@api_view(["GET"])
@permission_classes([AllowAny])
def user_products(request):
    products = Product.objects.filter(is_active=True).order_by("-id")
    serializer = ProductSerializer(products, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


# CART APIs


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def add_to_cart(request):
    product_id = request.data.get("product")
    quantity = int(request.data.get("quantity", 1))

    if not product_id:
        return Response(
            {"error": "Product ID is required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        product = Product.objects.get(id=product_id, is_active=True)
    except Product.DoesNotExist:
        return Response(
            {"error": "Product not found"},
            status=status.HTTP_404_NOT_FOUND,
        )

    cart, _ = Cart.objects.get_or_create(user=request.user)

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={"quantity": quantity},
    )

    if not created:
        cart_item.quantity += quantity
        cart_item.save()

    return Response({"message": "Product added to cart"}, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def view_cart(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    serializer = CartSerializer(cart)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def remove_cart_item(request, item_id):
    try:
        cart_item = CartItem.objects.get(id=item_id, cart__user=request.user)
        cart_item.delete()
    except CartItem.DoesNotExist:
        return Response(
            {"error": "Item not found"},
            status=status.HTTP_404_NOT_FOUND,
        )

    return Response({"message": "Item removed"}, status=status.HTTP_200_OK)


# CHECKOUT


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def checkout(request):
    user = request.user
    address = request.data.get("address")
    pincode = request.data.get("pincode")

    if not address or not pincode:
        return Response(
            {"error": "Address and pincode are required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    cart = Cart.objects.filter(user=user).prefetch_related("items__product").first()
    if not cart or not cart.items.exists():
        return Response({"error": "Cart is empty"}, status=status.HTTP_400_BAD_REQUEST)

    customer = get_or_create_customer_for_user(user)

    customer.address = address
    customer.pincode = pincode
    customer.save()

    with transaction.atomic():
        order = Order.objects.create(
            customer=customer,
            address=address,
            pincode=pincode,
        )

        for item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.quantity,
                price=item.product.price,
            )

        cart.items.all().delete()

        if not customer.has_purchased:
            customer.has_purchased = True
            customer.save(update_fields=["has_purchased"])

    return Response(
        {
            "message": "Order placed successfully",
            "order_id": str(order.order_id),
            "total_amount": order.total_amount,
        },
        status=status.HTTP_201_CREATED,
    )

# USER ORDER HISTORY


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def user_order_history(request):
    customer = Customer.objects.filter(user=request.user).first()
    if not customer:
        return Response([], status=status.HTTP_200_OK)

    orders = (
        Order.objects
        .filter(customer=customer)
        .prefetch_related("items", "items__product")
        .order_by("-created_at")
    )

    serializer = UserOrderHistorySerializer(orders, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)



# USER TICKETS


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def user_create_ticket(request):
   
    customer = Customer.objects.filter(user=request.user).first()

    serializer = TicketCreateSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    ticket = serializer.save(user=request.user, customer=customer)

    return Response(
        {
            "message": "Ticket created successfully",
            "ticket_id": ticket.id,
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def user_list_tickets(request):
   
    tickets = Ticket.objects.filter(user=request.user).order_by("-created_at")
    serializer = TicketUserListSerializer(tickets, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)



@api_view(["GET"])
@permission_classes([IsAuthenticated, IsAdminUser])
def admin_list_tickets(request):
    tickets = (
        Ticket.objects
        .select_related("user", "customer")
        .order_by("-created_at")
    )
    serializer = TicketAdminListSerializer(tickets, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(["PUT", "PATCH"])
@permission_classes([IsAuthenticated, IsAdminUser])
def admin_update_ticket_status(request, ticket_id):
    try:
        ticket = Ticket.objects.get(id=ticket_id)
    except Ticket.DoesNotExist:
        return Response({"error": "Ticket not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = TicketStatusUpdateSerializer(ticket, data=request.data, partial=True)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    serializer.save()
    return Response({"message": "Ticket status updated"}, status=status.HTTP_200_OK)
