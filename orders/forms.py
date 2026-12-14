from django import forms
from .models import PaymentMethod, DeliveryMethod

class CheckoutForm(forms.Form):
    customer_name = forms.CharField(
        label="Customer name", max_length=150,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter your name",
        }),
    )
    customer_phone = forms.CharField(
        label="Phone", max_length=30,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter your phone number",
        }),
    )
    customer_email = forms.EmailField(
        label="Email", required=False,
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "example@email.com",
        }),
    )
    delivery_address = forms.CharField(
        label="Delivery address", max_length=400, required=False,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Choose delivery address",
        }),
    )
    delivery_method = forms.CharField(
        label="Delivery method", choices=DeliveryMethod.choices,
        widget=forms.TextInput(attrs={
            "class": "form-control",
        }),
    )
    payment_method = forms.CharField(
        label="Payment method", choices=PaymentMethod.choices,
        widget=forms.TextInput(attrs={
            "class": "form-control",
        }),
    )
    comment = forms.CharField(
        label="Comment", required=False,
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 3,
            "placeholder": "Enter your comment",
        }),
    )