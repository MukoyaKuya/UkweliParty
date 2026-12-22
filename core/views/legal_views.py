"""Legal pages for privacy, terms, and cookies."""
from django.shortcuts import render


def privacy_policy(request):
    return render(request, 'core/privacy_policy.html')


def terms_of_service(request):
    return render(request, 'core/terms_of_service.html')


def cookie_policy(request):
    return render(request, 'core/cookie_policy.html')


