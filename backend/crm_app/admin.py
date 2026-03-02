from django.contrib import admin
from .models import Customer, Product, Order, OrderItem, Cart, CartItem


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "email", "phone", "user")
    search_fields = ("name", "email", "phone", "user__username")
    ordering = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "price", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)
    ordering = ("name",)

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "quantity", "price", "total_price")
    can_delete = False

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_id", "customer_name", "status", "created_at", "total_amount")
    list_filter = ("status", "created_at")
    search_fields = ("order_id", "customer__name", "customer__email")
    ordering = ("-created_at",)
    inlines = [OrderItemInline]

    def customer_name(self, obj):
        return obj.customer.name if obj.customer else "-"
    customer_name.short_description = "Customer"

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ("order_id_display", "product_name", "quantity", "price", "total_price")
    search_fields = ("order__order_id", "product__name")
    ordering = ("-id",)

    def order_id_display(self, obj):
        return obj.order.order_id
    order_id_display.short_description = "Order ID"

    def product_name(self, obj):
        return obj.product.name if obj.product else "-"
    product_name.short_description = "Product"

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "created_at", "total_amount")
    search_fields = ("user__username", "user__email")
    ordering = ("-created_at",)


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ("id", "cart", "user_display", "product", "quantity", "total_price")
    search_fields = ("cart__user__username", "product__name")
    ordering = ("-id",)

    def user_display(self, obj):
        return obj.cart.user.username if obj.cart and obj.cart.user else "-"
    user_display.short_description = "User"
