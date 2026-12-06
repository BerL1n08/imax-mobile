from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import BigIntegerField, Count, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (CategoryForm, CustomerForm, LeadForm, OrderForm, OrderItemFormSet,
                    ProductForm)
from .models import Category, Customer, Lead, Order, OrderItem, Product, revenue_between

PER_PAGE = 25


def perm(codename):
    return permission_required(f"core.{codename}", raise_exception=True)


def paginate(request, qs):
    return Paginator(qs, PER_PAGE).get_page(request.GET.get("page"))


def day_start(dt=None):
    dt = timezone.localtime(dt or timezone.now())
    return dt.replace(hour=0, minute=0, second=0, microsecond=0)


# ---------------------------------------------------------------- Dashboard

@login_required
def dashboard(request):
    today = day_start()
    tomorrow = today + timedelta(days=1)
    month_start = today.replace(day=1)
    live_orders = Order.objects.exclude(status=Order.Status.CANCELLED)

    profit_expr = ExpressionWrapper((F("price") - F("cost_price")) * F("quantity"),
                                    output_field=BigIntegerField())
    month_items = OrderItem.objects.filter(order__created_at__gte=month_start).exclude(
        order__status=Order.Status.CANCELLED)
    month_discount = live_orders.filter(created_at__gte=month_start).aggregate(
        s=Sum("discount"))["s"] or 0
    month_profit = (month_items.aggregate(s=Sum(profit_expr))["s"] or 0) - month_discount

    # Oxirgi 14 kunlik savdo grafigi
    start14 = today - timedelta(days=13)
    tz = timezone.get_current_timezone()
    daily = {
        row["day"]: row["s"]
        for row in OrderItem.objects.filter(order__created_at__gte=start14).exclude(
            order__status=Order.Status.CANCELLED)
        .annotate(day=TruncDate("order__created_at", tzinfo=tz)).values("day")
        .annotate(s=Sum(F("price") * F("quantity")))
    }
    chart = []
    for i in range(14):
        d = (start14 + timedelta(days=i)).date()
        chart.append({"date": d, "value": daily.get(d, 0) or 0})
    chart_max = max([c["value"] for c in chart] + [1])
    for c in chart:
        c["pct"] = round(c["value"] * 100 / chart_max, 1)

    month_leads = Lead.objects.filter(created_at__gte=month_start)
    leads_total = month_leads.count()
    leads_conv = month_leads.filter(status=Lead.Status.CONVERTED).count()

    ctx = {
        "today_revenue": revenue_between(today, tomorrow),
        "today_orders": live_orders.filter(created_at__gte=today).count(),
        "month_revenue": revenue_between(month_start, tomorrow),
        "month_profit": month_profit,
        "month_orders": live_orders.filter(created_at__gte=month_start).count(),
        "new_leads": Lead.objects.filter(status=Lead.Status.NEW).count(),
        "conversion": round(leads_conv * 100 / leads_total) if leads_total else 0,
        "customers_total": Customer.objects.count(),
        "chart": chart,
        "top_products": month_items.values("product__name").annotate(
            qty=Sum("quantity"), revenue=Sum(F("price") * F("quantity"))).order_by("-qty")[:5],
        "low_stock": Product.objects.filter(is_active=True, stock__lte=F("min_stock")).order_by("stock")[:8],
        "recent_orders": Order.objects.select_related("customer").prefetch_related("items")[:6],
        "recent_leads": Lead.objects.filter(status=Lead.Status.NEW)[:5],
        "status_counts": [
            (label, value, Order.objects.filter(status=value).count())
            for value, label in Order.Status.choices
        ],
    }
    return render(request, "core/dashboard.html", ctx)


# ---------------------------------------------------------------- Lidlar

@login_required
@perm("view_lead")
def lead_list(request):
    qs = Lead.objects.select_related("assigned_to")
    status = request.GET.get("status", "")
    q = request.GET.get("q", "").strip()
    if status:
        qs = qs.filter(status=status)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(phone__icontains=q.replace(" ", "")))
    return render(request, "core/lead_list.html", {
        "page": paginate(request, qs), "status": status, "q": q,
        "statuses": Lead.Status.choices,
    })


@login_required
@perm("view_lead")
def lead_detail(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    form = LeadForm(request.POST or None, instance=lead)
    if request.method == "POST":
        if not request.user.has_perm("core.change_lead"):
            messages.error(request, "Sizda lidni o'zgartirish huquqi yo'q.")
        elif form.is_valid():
            form.save()
            messages.success(request, "Lid yangilandi.")
            return redirect(lead)
    existing = Customer.objects.filter(phone=lead.phone).first()
    return render(request, "core/lead_detail.html", {
        "lead": lead, "form": form, "lines": lead.cart_lines(), "existing_customer": existing,
    })


@login_required
@perm("add_order")
@require_POST
@transaction.atomic
def lead_convert(request, pk):
    """Liddan mijoz (va savat bo'lsa — buyurtma) yaratadi."""
    lead = get_object_or_404(Lead.objects.select_for_update(), pk=pk)
    if lead.order_id:
        return redirect(lead.order)
    customer, created = Customer.objects.get_or_create(
        phone=lead.phone, defaults={"full_name": lead.name, "source": "site"})
    lead.customer = customer
    if not lead.assigned_to_id:
        lead.assigned_to = request.user
    lines = [ln for ln in lead.cart_lines() if ln["product"]]
    if not lines:
        lead.status = Lead.Status.CONTACTED
        lead.save()
        messages.info(request, "Savat bo'sh — mijoz uchun yangi buyurtma kiriting.")
        return redirect(f"{reverse('order_create')}?customer={customer.pk}")
    order = Order.objects.create(customer=customer, created_by=request.user,
                                 note=lead.message, delivery_address=customer.address)
    for ln in lines:
        OrderItem.objects.create(order=order, product=ln["product"], quantity=ln["qty"],
                                 price=ln["product"].price)
    lead.order = order
    lead.status = Lead.Status.CONVERTED
    lead.save()
    messages.success(request, f"Buyurtma {order.number} yaratildi. Tekshirib, tasdiqlang.")
    return redirect(order)


# ---------------------------------------------------------------- Mijozlar

@login_required
@perm("view_customer")
def customer_list(request):
    q = request.GET.get("q", "").strip()
    source = request.GET.get("source", "")
    qs = Customer.objects.annotate(order_count=Count("orders")).order_by("-created_at")
    if q:
        qs = qs.filter(Q(full_name__icontains=q) | Q(phone__icontains=q.replace(" ", "")))
    if source:
        qs = qs.filter(source=source)
    return render(request, "core/customer_list.html", {
        "page": paginate(request, qs), "q": q, "source": source,
        "sources": Customer.SOURCE_CHOICES,
    })


@login_required
@perm("view_customer")
def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    orders = customer.orders.prefetch_related("items__product")
    return render(request, "core/customer_detail.html", {
        "customer": customer, "orders": orders, "leads": customer.leads.all()[:10],
    })


def _model_form(request, form_class, instance, title, back_url):
    form = form_class(request.POST or None, request.FILES or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        messages.success(request, "Saqlandi.")
        return redirect(obj.get_absolute_url() if hasattr(obj, "get_absolute_url") else back_url)
    return render(request, "core/form.html", {"form": form, "title": title, "back_url": back_url})


@login_required
@perm("add_customer")
def customer_create(request):
    return _model_form(request, CustomerForm, None, "Yangi mijoz", "/customers/")


@login_required
@perm("change_customer")
def customer_edit(request, pk):
    c = get_object_or_404(Customer, pk=pk)
    return _model_form(request, CustomerForm, c, f"Mijozni tahrirlash: {c.full_name}",
                       c.get_absolute_url())


# ---------------------------------------------------------------- Mahsulotlar

@login_required
@perm("view_product")
def product_list(request):
    q = request.GET.get("q", "").strip()
    cat = request.GET.get("cat", "")
    low = request.GET.get("low") == "1"
    qs = Product.objects.select_related("category")
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(sku__icontains=q))
    if cat:
        qs = qs.filter(category__slug=cat)
    if low:
        qs = qs.filter(stock__lte=F("min_stock"))
    totals = Product.objects.aggregate(
        units=Sum("stock"),
        value=Sum(ExpressionWrapper(F("stock") * F("cost_price"), output_field=BigIntegerField())))
    return render(request, "core/product_list.html", {
        "page": paginate(request, qs), "q": q, "cat": cat, "low": low,
        "categories": Category.objects.all(), "totals": totals,
    })


@login_required
@perm("add_product")
def product_create(request):
    return _model_form(request, ProductForm, None, "Yangi mahsulot", "/products/")


@login_required
@perm("change_product")
def product_edit(request, pk):
    p = get_object_or_404(Product, pk=pk)
    return _model_form(request, ProductForm, p, f"Mahsulotni tahrirlash: {p.name}", "/products/")


@login_required
@perm("add_category")
def category_create(request):
    return _model_form(request, CategoryForm, None, "Yangi kategoriya", "/products/")


# ---------------------------------------------------------------- Buyurtmalar

@login_required
@perm("view_order")
def order_list(request):
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    qs = Order.objects.select_related("customer").prefetch_related("items")
    if q:
        num = q.lstrip("#").lstrip("0")
        cond = Q(customer__full_name__icontains=q) | Q(customer__phone__icontains=q.replace(" ", ""))
        if num.isdigit():
            cond |= Q(pk=int(num))
        qs = qs.filter(cond)
    if status:
        qs = qs.filter(status=status)
    return render(request, "core/order_list.html", {
        "page": paginate(request, qs), "q": q, "status": status, "statuses": Order.Status.choices,
    })


@login_required
@perm("view_order")
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related("customer", "created_by"), pk=pk)
    return render(request, "core/order_detail.html", {
        "order": order, "items": order.items.select_related("product"),
        "statuses": Order.Status.choices,
    })


def _warn_negative_stock(request, order):
    bad = [i.product for i in order.items.select_related("product") if i.product.stock < 0]
    if bad:
        messages.warning(request, "Omborda yetarli emas (qoldiq manfiy): " +
                         ", ".join(p.name for p in bad))


def _order_form(request, order):
    is_new = order is None
    initial = {}
    if is_new and request.GET.get("customer"):
        initial["customer"] = request.GET["customer"]
    form = OrderForm(request.POST or None, instance=order, initial=initial)
    formset = OrderItemFormSet(request.POST or None, instance=order or Order(), prefix="items")
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            if not is_new:
                order.release_stock()  # eski miqdorlarni qaytarib, yangisini qayta ayiramiz
            obj = form.save(commit=False)
            if is_new:
                obj.created_by = request.user
            obj.save()
            formset.instance = obj
            formset.save()
            obj.sync_stock()
        _warn_negative_stock(request, obj)
        messages.success(request, f"Buyurtma {obj.number} saqlandi.")
        return redirect(obj)
    products = Product.objects.filter(is_active=True).values("id", "price", "stock")
    return render(request, "core/order_form.html", {
        "form": form, "formset": formset, "order": order,
        "title": "Yangi buyurtma" if is_new else f"Buyurtma {order.number} — tahrirlash",
        "product_prices": {p["id"]: p["price"] for p in products},
    })


@login_required
@perm("add_order")
def order_create(request):
    return _order_form(request, None)


@login_required
@perm("change_order")
def order_edit(request, pk):
    return _order_form(request, get_object_or_404(Order, pk=pk))


@login_required
@perm("change_order")
@require_POST
def order_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    status = request.POST.get("status")
    if status in Order.Status.values:
        order.set_status(status)
        if request.POST.get("is_paid") is not None:
            order.is_paid = request.POST.get("is_paid") == "1"
            order.save(update_fields=["is_paid"])
        _warn_negative_stock(request, order)
        messages.success(request, f"Holat: {order.get_status_display()}")
    return redirect(order)
