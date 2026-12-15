from decimal import Decimal
from django.db import transaction
from django.http import Http404
import logging
from .emails import send_order_confirmation
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .cart import Cart
from .forms import CheckoutForm
from .models import Order, OrderItem, PaymentMethod
from .payments import confirm_payment, create_stripe_checkout_session
from books.models import Book

logger = logging.getLogger(__name__)
CART_SESSION_ID = "cart"

__all__ = (
    "cart_detail", "cart_add", "cart_update", "checkout", "order_success",
    # "my_orders",
)

def cart_detail(request):
    cart = Cart(request)
    return render(request, "orders/cart.html", {
        "items": list(cart),
        "total": cart.get_total_price(),
    })

@require_POST
def cart_add(request, book_id):
    book = get_object_or_404(Book, pk=book_id)

    cart = Cart(request)
    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1
    quantity = max(quantity, 1)

    if cart.get_quantity(book) + quantity > book.stock:
        messages.error(request, f"Only {book.stock} in stock.")
        return redirect("books:book_detail", pk=book.pk)

    cart.add(book, quantity)
    messages.success(request, f'"{book.title}" added to cart.')
    return redirect("orders:cart")

@require_POST
def cart_update(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    cart = Cart(request)

    if request.POST.get("action") == "remove":
        cart.remove(book)
        return redirect("orders:cart")

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity < 1:
        cart.remove(book)
    elif quantity > book.stock:
        cart.set_quantity(book, book.stock)
        messages.warning(request, f"Only {book.title} in stock.")
    else:
        cart.set_quantity(book, quantity)

    return redirect("orders:cart")

def checkout(request):
    cart = Cart(request)
    if len(cart) == 0:
        messages.error(request, "Your cart is empty.")
        return redirect("orders:cart")

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    ids = sorted(int(pk) for pk in cart.cart.keys())
                    books = {
                        b.pk: b
                        for b in Book.objects.select_for_update().filter(pk__in=ids).order_by("pk")
                    }

                    order = Order.objects.create(
                        user=request.user if request.user.is_authenticated else None,
                        **form.cleaned_data,
                    )

                    for pk_str, qty in cart.cart.items():
                        qty = int(qty)
                        book = books.get(int(pk_str))
                        if book is None:
                            raise ValueError("One of the books is no longer available.")
                        if qty > book.stock:
                            raise ValueError(f'Not enough stock for "{book.title}".')

                        OrderItem.objects.create(
                            order=order,
                            book=book,
                            quantity=qty,
                            unit_price=book.price,
                        )
                        book.stock -= qty
                        book.save(update_fields=["stock"])

                    order.recalculate_totals()
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect("orders:cart")

            cart.clear()
            request.session["last_order_id"] = order.pk

            try:
                send_order_confirmation(order)
            except Exception:
                logger.exception("Failed to send confirmation email for order %s", order.pk)

            if order.payment_method == PaymentMethod.CARD:
                try:
                    checkout_url = create_stripe_checkout_session(request, order)
                except Exception:
                    logger.exception("Stripe error for order %s", order.pk)
                    messages.error(
                        request,
                        "Could not start the payment. Your order is saved but not paid yet.",
                    )
                    return redirect("orders:order_success", order_id=order.pk)
                return redirect(checkout_url)

            messages.success(request, "Order created successfully.")
            return redirect("orders:order_success", order_id=order.pk)
    else:
        initial = {}
        if request.user.is_authenticated:
            initial = {
                "customer_name": request.user.get_full_name(),
                "customer_email": request.user.email,
            }
        form = CheckoutForm(initial=initial)

    return render(request, "orders/checkout.html", {
        "form": form,
        "items": list(cart),
        "total": cart.get_total_price(),
    })

def _can_view_order(request, order):
    is_owner = request.user.is_authenticated and order.user_id == request.user.pk
    just_created = request.session.get("last_order_id") == order.pk
    return is_owner or just_created

def order_success(request, order_id):
    order = get_object_or_404(Order.objects.prefetch_related("items__book"), pk=order_id)
    if not _can_view_order(request, order):
        raise Http404
    return render(request, "orders/order_success.html", {"order": order})

def payment_success(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    if not _can_view_order(request, order):
        raise Http404

    session_id = request.GET.get("session_id")
    if session_id:
        try:
            if confirm_payment(order, session_id):
                messages.success(request, "Payment received. Thank you!")
            else:
                messages.warning(request, "Payment is not confirmed yet.")
        except Exception:
            logger.exception("Could not confirm payment for order %s", order.pk)
            messages.warning(request, "We could not confirm the payment yet.")
    return redirect("orders:order_success", order_id=order.pk)


def payment_cancel(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    if not _can_view_order(request, order):
        raise Http404
    messages.warning(request, "Payment cancelled. Your order is saved but not paid.")
    return redirect("orders:order_success", order_id=order.pk)