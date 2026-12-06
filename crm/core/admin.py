from django.contrib import admin

from .models import Category, Customer, Lead, Order, OrderItem, Product

admin.site.site_header = "IMax Mobile CRM — boshqaruv"
admin.site.site_title = "IMax CRM"
admin.site.index_title = "Ma'lumotlar bazasi"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "category", "price", "cost_price", "stock", "is_active")
    list_filter = ("category", "is_active")
    search_fields = ("name", "sku")
    list_editable = ("price", "stock", "is_active")


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "source", "created_at")
    list_filter = ("source",)
    search_fields = ("full_name", "phone")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1
    autocomplete_fields = ("product",)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("number", "customer", "status", "payment_method", "is_paid", "created_at")
    list_filter = ("status", "payment_method", "is_paid")
    search_fields = ("customer__full_name", "customer__phone")
    autocomplete_fields = ("customer",)
    inlines = [OrderItemInline]

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        form.instance.sync_stock()


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "topic", "status", "assigned_to", "created_at")
    list_filter = ("status", "topic")
    search_fields = ("name", "phone")
