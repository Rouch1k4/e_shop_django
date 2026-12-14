from decimal import Decimal

from books.models import Book

class Cart:
    SESSION_KEY = 'cart'

    def __init__(self, request):
        self.session = request.session
        self.cart = self.session.setdefault(self.SESSION_KEY, {})

    def add(self, book, quantity=1):
        key = str(book.pk)
        self.cart[key] = int(self.cart.get(key, 0)) + quantity
        self.save()

    def set_quantity(self, book, quantity):
        self.cart[str(book.pk)] = quantity
        self.save()

    def remove(self, book):
        self.cart.pop(str(book.pk), None)
        self.save()

    def clear(self):
        self.session.pop(self.SESSION_KEY, None)
        self.session.modified = True

    def save(self):
        self.session.modified = True

    def get_quantity(self, book):
        return int(self.cart.get(str(book.pk), 0))

    def __iter__(self):
        books = Book.objects.filter(pk__in=self.cart.keys()).select_related('category')
        for book in books:
            quantity = int(self.cart[str(book.pk)])
            yield {
                'book': book,
                'quantity': quantity,
                'line_total': book.price * quantity,
            }

    def __len__(self):
        return sum(int(q) for q in self.cart.values())

    def get_total_price(self):
        return sum((item['line_total'] for item in self), Decimal('0'))

