from django.contrib import admin

from .models import Order, OrderItem

class OrderItemInLine(admin.TabularInline):
    model = OrderItem
    extra = 0
    raw_id_fields = ('book',)
    fields = ("book", "quantity", "unit_price", "line_total")
    readonly_fields = ("line_total",)

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number", "customer_name", "user", "status",
        "payment_status", "total_quantity", "total_amount", "created_at",
    )
    list_filter = ("status","payment_status","payment_method","delivery_method", "created_at")
    search_fields = ("order_number", "customer_name", "customer_phone", "customer_email")
    list_select_related = ("user",)
    readonly_fields = ("order_number", "total_quantity", "total_amount", "created_at", "updated_at")
    inlines = [OrderItemInLine]

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        form.instance.recalculate_totals()
