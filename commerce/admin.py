from django.contrib import admin, messages
from django.db.models import Count
from django.utils.text import slugify
from unfold.admin import ModelAdmin, TabularInline
from .models import Vendor, Product, VendorReport, VendorApplication

class ProductInline(TabularInline):
    model = Product
    extra = 1
    fields = ('name', 'slug', 'price', 'is_available', 'image')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Vendor)
class VendorAdmin(ModelAdmin):
    list_display = ('name', 'product_count', 'contact_email', 'is_active', 'is_verified', 'created_at')
    list_filter = ('is_active', 'is_verified', 'created_at')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('is_active', 'is_verified')
    inlines = [ProductInline]
    list_per_page = 25

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(product_total=Count('products'))

    @admin.display(description="Products")
    def product_count(self, obj):
        return obj.product_total

@admin.register(Product)
class ProductAdmin(ModelAdmin):
    list_display = ('name', 'vendor', 'price', 'is_available')
    list_select_related = ('vendor',)
    list_filter = ('is_available', 'vendor')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    list_per_page = 25

@admin.register(VendorReport)
class VendorReportAdmin(ModelAdmin):
    list_display = ('vendor', 'issue_type', 'email', 'created_at', 'is_resolved')
    list_select_related = ('vendor',)
    list_filter = ('issue_type', 'is_resolved', 'created_at')
    search_fields = ('vendor__name', 'description', 'email')
    list_editable = ('is_resolved',)
    readonly_fields = ('created_at',)


@admin.register(VendorApplication)
class VendorApplicationAdmin(ModelAdmin):
    list_display = ('business_name', 'full_name', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('business_name', 'full_name', 'email', 'phone_number', 'location')
    list_editable = ('status',)
    readonly_fields = ('created_at',)
    actions = ('mark_in_review', 'approve_and_create_vendors')
    fieldsets = (
        ('Contact Information', {
            'fields': ('full_name', 'business_name', 'email', 'phone_number', 'county', 'constituency', 'ward', 'location')
        }),
        ('Business Details', {
            'fields': ('product_categories', 'business_description', 'social_links')
        }),
        ('Status & Review', {
            'fields': ('status', 'notes', 'created_at')
        }),
    )

    @admin.action(description="Mark selected applications as in review")
    def mark_in_review(self, request, queryset):
        updated = queryset.exclude(status='approved').update(status='reviewing')
        self.message_user(request, f"{updated} application(s) moved to in review.", messages.SUCCESS)

    @admin.action(description="Approve applications and create vendor profiles")
    def approve_and_create_vendors(self, request, queryset):
        created = 0
        for application in queryset.select_related('county'):
            vendor = Vendor.objects.filter(name=application.business_name).first()
            if vendor is None:
                base_slug = slugify(application.business_name) or 'vendor'
                candidate = base_slug
                suffix = 2
                while Vendor.objects.filter(slug=candidate).exists():
                    candidate = f"{base_slug}-{suffix}"
                    suffix += 1
                vendor = Vendor.objects.create(
                    name=application.business_name,
                    slug=candidate,
                    description=application.business_description,
                    contact_phone=application.phone_number,
                    contact_email=application.email,
                    is_active=True,
                    is_verified=True,
                )
                created += 1
            else:
                vendor.is_active = True
                vendor.is_verified = True
                vendor.save(update_fields=('is_active', 'is_verified'))
            application.status = 'approved'
            application.save(update_fields=('status',))
        self.message_user(
            request,
            f"Approved {queryset.count()} application(s); created {created} vendor profile(s).",
            messages.SUCCESS,
        )
