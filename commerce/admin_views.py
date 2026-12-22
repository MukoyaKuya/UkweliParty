from django.contrib import admin
from django.shortcuts import render
from django.urls import reverse

from .models import Product, Vendor, VendorApplication, VendorReport


def shop_dashboard(request):
    """A single admin landing page for the shop's day-to-day workflow."""
    context = {
        **admin.site.each_context(request),
        "title": "Shop management",
        "vendor_count": Vendor.objects.count(),
        "active_vendor_count": Vendor.objects.filter(is_active=True).count(),
        "product_count": Product.objects.count(),
        "available_product_count": Product.objects.filter(is_available=True).count(),
        "pending_application_count": VendorApplication.objects.filter(status="pending").count(),
        "open_report_count": VendorReport.objects.filter(is_resolved=False).count(),
        "recent_applications": VendorApplication.objects.select_related("county").order_by("-created_at")[:5],
        "recent_reports": VendorReport.objects.select_related("vendor").filter(is_resolved=False)[:5],
        "links": {
            "vendors": reverse("admin:commerce_vendor_changelist"),
            "add_vendor": reverse("admin:commerce_vendor_add"),
            "products": reverse("admin:commerce_product_changelist"),
            "add_product": reverse("admin:commerce_product_add"),
            "applications": reverse("admin:commerce_vendorapplication_changelist"),
            "reports": reverse("admin:commerce_vendorreport_changelist"),
            "storefront": "/shop/",
            "storefront_copy": reverse("admin:core_sitesettings_copy"),
        },
        "can_manage_vendors": request.user.has_perm("commerce.view_vendor"),
        "can_add_vendor": request.user.has_perm("commerce.add_vendor"),
        "can_manage_products": request.user.has_perm("commerce.view_product"),
        "can_add_product": request.user.has_perm("commerce.add_product"),
        "can_manage_applications": request.user.has_perm("commerce.view_vendorapplication"),
        "can_manage_reports": request.user.has_perm("commerce.view_vendorreport"),
        "can_edit_storefront": request.user.has_perm("core.change_sitesettings"),
    }
    return render(request, "admin/commerce/shop_dashboard.html", context)
