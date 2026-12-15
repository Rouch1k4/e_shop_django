from django.db import models
import uuid
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.db import models
from django.conf import settings

class Status(models.TextChoices):
    NEW = "new", "New"
    CONFIRMED = "confirmed", "Confirmed"
    PROCESSING = "processing", "Processing"
    SHIPPED = "shipped", "Shipped"
    DELIVERED = "delivered", "Delivered"
    CANCELLED = "cancelled", "Cancelled"


class PaymentStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PAID = "paid", "Paid"
    FAILED = "failed", "Failed"
    REFUNDED = "refunded", "Refunded"
    PARTIALLY_REFUNDED = "partially_refunded", "Partially refunded"


class PaymentMethod(models.TextChoices):
    CASH = "cash", "Cash"
    CARD = "card", "Bank card"
    BANK_TRANSFER = "bank_transfer", "Bank transfer"
    CASH_ON_DELIVERY = "cash_on_delivery", "Cash on delivery"


class DeliveryMethod(models.TextChoices):
    DHL = "DHL", "DHL"
    UPS = "UPS", "UPS"
    FEDEX = "FEDEX", "FEDEX"
    COURIER = "courier", "Courier"


class Order(models.Model):
    order_number = models.UUIDField(
        "Order number", default=uuid.uuid4, unique=True, editable=False,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="orders",
        verbose_name="User",
    )
    customer_name = models.CharField("Customer name", max_length=150, blank=True)
    customer_phone = models.CharField("Phone", max_length=30, blank=True)
    customer_email = models.EmailField("Email", blank=True)

    status = models.CharField(
        "Status", max_length=20,
        choices=Status.choices, default=Status.NEW,
    )
    total_quantity = models.PositiveIntegerField("Total quantity", default=0)
    total_amount = models.DecimalField(
        "Total amount", max_digits=12, decimal_places=2, default=0,
    )
    comment = models.TextField("Comment", blank=True)
    delivery_address = models.CharField("Delivery address", max_length=500, blank=True)
    created_at = models.DateTimeField("Created at", auto_now_add=True)
    updated_at = models.DateTimeField("Updated at", auto_now=True)
    payment_status = models.CharField(
        "Payment status", max_length=20,
        choices=PaymentStatus.choices, default=PaymentStatus.PENDING,
    )
    payment_method = models.CharField(
        "Payment method", max_length=20, choices=PaymentMethod.choices, blank=True,
    )
    delivery_method = models.CharField(
        "Delivery method", max_length=20, choices=DeliveryMethod.choices, blank=True,
    )
    tracking_number = models.CharField("Tracking number", max_length=100, blank=True)

    class Meta:
        verbose_name = "Order"
        verbose_name_plural = "Orders"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order {self.order_number}"

    def recalculate_totals(self):
        items = list(self.items.all())
        self.total_quantity = sum(item.quantity for item in items)
        self.total_amount = sum(
            (item.quantity * item.unit_price for item in items), Decimal("0.00"),
        )
        self.save(update_fields=["total_quantity", "total_amount", "updated_at"])


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name="items",
        verbose_name="Order",
    )
    book = models.ForeignKey(
        "books.Book", on_delete=models.PROTECT, related_name="order_items",
        verbose_name="Book",
    )
    quantity = models.PositiveIntegerField(
        "Quantity", validators=[MinValueValidator(1)],
    )
    unit_price = models.DecimalField(
        "Unit price at the time of order", max_digits=10,
        decimal_places=2, validators=[MinValueValidator(0)],
    )

    class Meta:
        verbose_name = "Order item"
        verbose_name_plural = "Order items"
        constraints = [
            models.UniqueConstraint(
                fields=["order", "book"], name="unique_book_per_order",
            ),
        ]

    def __str__(self):
        return f"{self.book} × {self.quantity}"

    @property
    def line_total(self):
        if self.quantity is None or self.unit_price is None:
            return Decimal("0")
        return self.quantity * self.unit_price
