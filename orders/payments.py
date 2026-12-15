import stripe
from django.conf import settings
from django.urls import reverse

from .models import PaymentStatus, Status

def create_stripe_checkout_session(request, order):
    stripe.api_key = settings.STRIPE_SECRET_KEY

    line_items = [
        {
            "price_data": {
                "currency": settings.STORE_CURRENCY,
                "product_data": {"name": item.book.title},
                "unit_amount": int(round(item.unit_price * 100)),
            },
            "quantity": item.quantity,
        }
        for item in order.items.select_related("book")
    ]

    success_url = (
            request.build_absolute_uri(reverse("orders:payment_success", args=[order.pk]))
            + "?session_id={CHECKOUT_SESSION_ID}"
    )
    cancel_url = request.build_absolute_uri(
        reverse("orders:payment_cancel", args=[order.pk])
    )

    params = {
        "mode": "payment",
        "line_items": line_items,
        "success_url": success_url,
        "cancel_url": cancel_url,
        "client_reference_id": str(order.pk),
        "metadata": {"order_id": str(order.pk), "order_number": str(order.order_number)},
    }
    if order.customer_email:
        params["customer_email"] = order.customer_email

    session = stripe.checkout.Session.create(**params)
    return session.url


def confirm_payment(order, session_id):
    """Питає Stripe, чи сесія оплачена. Повертає True/False."""
    stripe.api_key = settings.STRIPE_SECRET_KEY
    session = stripe.checkout.Session.retrieve(session_id)

    # сесія має належати саме цьому замовленню і бути оплаченою
    if session.client_reference_id != str(order.pk):
        return False
    if session.payment_status != "paid":
        return False

    if order.payment_status != PaymentStatus.PAID:
        order.payment_status = PaymentStatus.PAID
        order.status = Status.CONFIRMED
        order.save(update_fields=["payment_status", "status", "updated_at"])
    return True
