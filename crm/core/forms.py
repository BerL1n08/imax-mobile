from django import forms
from django.contrib.auth import get_user_model

from .models import Category, Customer, Lead, Order, OrderItem, Product, normalize_phone


class StyledMixin:
    """Barcha maydonlarga bir xil CSS klass beradi."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            w = field.widget
            if isinstance(w, forms.CheckboxInput):
                w.attrs.setdefault("class", "check")
            else:
                w.attrs.setdefault("class", "input")


class CustomerForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["full_name", "phone", "address", "source", "note"]
        widgets = {
            "phone": forms.TextInput(attrs={"placeholder": "+998 90 123 45 67", "inputmode": "tel"}),
            "note": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data["phone"])
        if len(phone) != 13 or not phone.startswith("+998"):
            raise forms.ValidationError("Raqamni to'liq kiriting: +998 XX XXX XX XX")
        qs = Customer.objects.filter(phone=phone)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Bu raqam bilan mijoz allaqachon bor.")
        return phone


class ProductForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "sku", "category", "price", "old_price", "cost_price", "stock", "min_stock",
                  "image", "image_url", "is_new", "rating", "reviews_count", "site_id",
                  "show_on_site", "is_active"]
        widgets = {"image": forms.ClearableFileInput(attrs={"accept": "image/*"})}

    def clean_image(self):
        img = self.cleaned_data.get("image")
        if img and hasattr(img, "size") and img.size > 3 * 1024 * 1024:
            raise forms.ValidationError("Rasm 3 MB dan katta bo'lmasin.")
        return img


class CategoryForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "slug"]


class OrderForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Order
        fields = ["customer", "status", "payment_method", "is_paid", "discount",
                  "delivery_address", "note"]
        widgets = {"note": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["customer"].queryset = Customer.objects.order_by("full_name")


class OrderItemForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = ["product", "quantity", "price"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        products = Product.objects.filter(is_active=True).select_related("category")
        if self.instance.pk:  # sotuvdan olingan mahsulot eski buyurtmada ko'rinib tursin
            products = Product.objects.filter(pk=self.instance.product_id) | products
        self.fields["product"].queryset = products.distinct()
        self.fields["price"].required = False
        self.fields["price"].help_text = ""
        self.fields["quantity"].widget.attrs["min"] = 1

    def clean(self):
        data = super().clean()
        if data.get("product") and not data.get("price"):
            data["price"] = data["product"].price
        return data


OrderItemFormSet = forms.inlineformset_factory(
    Order, OrderItem, form=OrderItemForm, extra=0, can_delete=True, min_num=1, validate_min=True,
)


class LeadForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Lead
        fields = ["status", "assigned_to", "comment"]
        widgets = {"comment": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assigned_to"].queryset = get_user_model().objects.filter(is_active=True)
