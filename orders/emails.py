from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

def send_order_confirmation(order):
    if not order.customer_email:
        return

    subject = f"Order {order.order_number} confirmed"
    message = render_to_string("orders/emails/order_confirmation.txt", {"order": order})
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [order.customer_email],
        fail_silently=False,
    )