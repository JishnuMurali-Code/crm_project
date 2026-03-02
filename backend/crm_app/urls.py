from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    CustomerViewSet,
    ProductViewSet,
    OrderViewSet,
    user_register,
    user_login,
    user_products,
    add_to_cart,
    view_cart,
    remove_cart_item,
    checkout,
    user_order_history,
    user_create_ticket,
    user_list_tickets,
    admin_list_tickets,
    admin_update_ticket_status,
)



router = DefaultRouter()
router.register(r"customers", CustomerViewSet, basename="customers")
router.register(r"products", ProductViewSet, basename="products")
router.register(r"orders", OrderViewSet, basename="orders")

# URL PATTERNS

urlpatterns = [

    path("", include(router.urls)),

    # USER AUTH
 
    path("user/register/", user_register, name="user_register"),
    path("user/login/", user_login, name="user_login"),

   
    # USER PRODUCTS (PUBLIC)
  
    path("user/products/", user_products, name="user_products"),

   
    # USER ORDER HISTORY (JWT REQUIRED)
    
    path("user/orders/history/", user_order_history, name="user_order_history"),

    
    # CART (USER JWT REQUIRED)
   
    path("cart/add/", add_to_cart, name="add_to_cart"),
    path("cart/", view_cart, name="view_cart"),
    path("cart/item/<int:item_id>/delete/", remove_cart_item, name="remove_cart_item"),

    
    # CHECKOUT (USER JWT REQUIRED)
    
    path("cart/checkout/", checkout, name="checkout"),

    # USER TICKETS
 
    path("tickets/", user_create_ticket, name="user_create_ticket"),
    path("tickets/my/", user_list_tickets, name="user_list_tickets"),


    # ADMIN TICKETS
    
    path("admin/tickets/", admin_list_tickets, name="admin_list_tickets"),
    path(
        "admin/tickets/<int:ticket_id>/status/",
        admin_update_ticket_status,
        name="admin_update_ticket_status",
    ),
]
