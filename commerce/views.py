from django.conf import settings
from django.contrib import messages
from django.db.models import Prefetch
from django.shortcuts import render, get_object_or_404, redirect
from django_ratelimit.decorators import ratelimit
from core.utils.request import ratelimit_client_ip

from core.models import County
from .models import Vendor, Product, VendorApplication
from .forms import VendorReportForm, VendorApplicationForm


def shop(request):
    available_products = Product.objects.filter(is_available=True).order_by('id')
    vendors = Vendor.objects.filter(is_active=True).prefetch_related(
        Prefetch('products', queryset=available_products)
    )
    return render(request, 'core/shop_list.html', {'vendors': vendors})


def vendor_detail(request, vendor_slug):
    vendor = get_object_or_404(Vendor, slug=vendor_slug, is_active=True)
    products = vendor.products.filter(is_available=True).order_by('id')
    return render(request, 'core/vendor_detail.html', {'vendor': vendor, 'products': products})


def product_detail(request, vendor_slug, product_slug):
    vendor = get_object_or_404(Vendor, slug=vendor_slug, is_active=True)
    product = get_object_or_404(Product, slug=product_slug, vendor=vendor, is_available=True)

    available = vendor.products.filter(is_available=True)
    prev_product = available.filter(id__lt=product.id).order_by('-id').first()
    next_product = available.filter(id__gt=product.id).order_by('id').first()

    return render(request, 'core/product_detail.html', {
        'vendor': vendor,
        'product': product,
        'prev_product': prev_product,
        'next_product': next_product,
    })


@ratelimit(key=ratelimit_client_ip, rate='5/m', method='POST', block=True)
def report_vendor(request, vendor_slug):
    vendor = get_object_or_404(Vendor, slug=vendor_slug, is_active=True)
    if request.method == 'POST':
        form = VendorReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.vendor = vendor
            report.save()
            messages.success(request, f"Your report for {vendor.name} has been sent. Please wait for a response in a few minutes.")
            return redirect('vendor_detail', vendor_slug=vendor.slug)
        messages.error(request, "Please correct the highlighted report fields.")
    else:
        form = VendorReportForm()

    return render(request, 'core/report_vendor.html', {
        'vendor': vendor,
        'form': form,
    })


@ratelimit(key=ratelimit_client_ip, rate='5/m', method='POST', block=True)
def vendor_application(request):
    """View for handling new vendor registration applications."""
    if request.method == 'POST':
        form = VendorApplicationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Your application has been received! Our team will review your business and get in touch with you soon.")
            return redirect('shop')
        messages.error(request, "Please correct the highlighted application fields.")
    else:
        form = VendorApplicationForm()

    counties = County.objects.all().order_by('name')
    return render(request, 'core/vendor_application.html', {
        'form': form,
        'counties': counties,
        'google_maps_api_key': getattr(settings, 'GOOGLE_MAPS_API_KEY', ''),
    })
