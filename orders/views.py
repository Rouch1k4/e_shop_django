from decimal import Decimal

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from books.models import Book

CART_SESSION_ID = "cart"

__all__ = (
    "cart_detail", "cart_add", "cart_update", "checkout", "order_success",
    # "my_orders",
)

def cart_detail(request):
    cart = request.session.get(CART_SESSION_ID, {})
    books = Book.objects.filter(pk__in=cart.keys()).select_related("category")

    items = []
    total = Decimal("0.00")
    for book in books:
        quantity = int(cart[str(book.pk)])
        line_total = book.price * quantity

        items.append({"book": book, "quantity": quantity, "line_total": line_total,})
        total += line_total

    return render(
        request, "orders/cart.html", {"items": items, "total": total,}
    )

@require_POST
def cart_add(request, book_id):
    book = get_object_or_404(Book, pk=book_id)

    cart = request.session.get(CART_SESSION_ID, {})
    key = str(book.pk)

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity < 1:
        messages.error(request, "Quantity must be at least 1.")
        return redirect("books:book_detail", pk=book.pk)

    cart[key] = int(cart.get(key, 0)) + quantity
    request.session[CART_SESSION_ID] = cart
    request.session.modified = True

    messages.success(request, "added to cart.")
    return redirect("orders:cart")

@require_POST
def cart_update(request, book_id):
    cart = request.session.get(CART_SESSION_ID, {})
    key = str(book_id)

    if key not in cart:
        return redirect("orders:cart")

    if request.POST.get("action") == "remove":
        cart.pop(key)
    else:
        book = get_object_or_404(Book, pk=book_id)

        try:
            quantity = int(request.POST.get("quantity", 1))
        except (TypeError, ValueError):
            quantity = 1

        if quantity < 1:
            cart.pop(key)
        elif quantity > book.stock:
            cart[key] = book.stock
            messages.warning(request, f"Only {book.stock} in stock, quantity adjusted.")
        else:
            cart[key] = quantity

    request.session[CART_SESSION_ID] = cart
    request.session.modified = True
    return redirect("orders:cart")