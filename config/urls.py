"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin

from django.urls import path, include
from django.http import HttpResponse
from django.views.generic import RedirectView, TemplateView

# Placed here to ensure AppRegistry is ready
import django
# -------------------------------------------------------------

from core import views as core_views
from core.views.home_structure import home_structure
from core.views.health import readiness
from core.views.editorial_login import EditorialLoginView
from core.views import mastercheck_views
from users import views as user_views
from finance import views as finance_views
from aspirants import views as aspirants_views
from commerce.admin_views import shop_dashboard

urlpatterns = [
    # PWA (Keep outside i18n)
    path('sw.js', TemplateView.as_view(template_name='sw.js', content_type='application/javascript'), name='sw.js'),
    path('manifest.json', TemplateView.as_view(template_name='manifest.json', content_type='application/manifest+json'), name='manifest.json'),
    path('offline/', TemplateView.as_view(template_name='offline.html'), name='offline'),
]

urlpatterns += [
    path('editorial/', RedirectView.as_view(pattern_name='editorial_login'), name='editorial_entry'),
    path('editorial/login/', EditorialLoginView.as_view(), name='editorial_login'),
    path("admin/home-structure/", admin.site.admin_view(home_structure), name="home_structure"),
    path('admin/shop/', admin.site.admin_view(shop_dashboard), name='commerce_shop_dashboard'),
    path('admin/', admin.site.urls),
    
    # Core
    path('', core_views.home, name='home'),
    path('ready/', readiness, name='readiness'),
    path('ping/', lambda request: HttpResponse('pong')),
    path('about/', core_views.about, name='about'),
    path('manifesto-list/', core_views.manifesto_list, name='manifesto_list'),
    
    # Users
    path('join/', user_views.join, name='join'),
    path('join-coordinator/', user_views.join_coordinator, name='join_coordinator'),
    path('join/success/', user_views.join_success, name='join_success'),
    path('member/<uuid:uuid>/card/', user_views.download_card, name='download_card'),
    path('member/<uuid:uuid>/card/status/', user_views.check_card_status, name='check_card_status'),
    path('check-id/', user_views.check_id_number, name='check_id'),
    
    # Finance
    path('donate/', finance_views.donate, name='donate'),
    path('donate/mpesa/callback/', finance_views.mpesa_callback, name='mpesa_callback'),
    
    # Navigation
    path('manifesto/', core_views.manifesto, name='manifesto'),
    path('manifesto/<str:slug>/', core_views.manifesto_detail, name='manifesto_detail'),
    path('manifesto/marijuana/country/<slug:country_slug>/', core_views.cannabis_country_detail, name='cannabis_country_detail'),
    path('gallery/', core_views.gallery, name='gallery'),
    path('leader/<slug:slug>/', core_views.leader_detail, name='leader_detail'),
    path('events/', core_views.events, name='events'),
    path('roles/<slug:slug>/', aspirants_views.role_detail, name='role_detail'),
    path('events/<uuid:uuid>/gate-pass/', core_views.download_gate_pass, name='download_gate_pass'),
    path('gate-pass/<uuid:gate_pass_uuid>/status/', core_views.check_gate_pass_status, name='check_gate_pass_status'),
    path('shop/', include('commerce.urls')),
    path('resources/<int:pk>/preview/', core_views.resource_preview, name='resource_preview'),
    path('resources/', core_views.resources, name='resources'),
    path('analytics/', core_views.dashboard, name='dashboard'),
    path('mastercheck/', mastercheck_views.mastercheck_dashboard, name='mastercheck_dashboard'),
    path('mastercheck/issue/<int:pk>/', mastercheck_views.mastercheck_issue_detail, name='mastercheck_issue_detail'),
    path('mastercheck/issue/<int:pk>/action/', mastercheck_views.mastercheck_issue_action, name='mastercheck_issue_action'),
    path('mastercheck/test-error/', mastercheck_views.mastercheck_test_error, name='mastercheck_test_error'),
    path('mastercheck/prune/', mastercheck_views.mastercheck_prune, name='mastercheck_prune'),
    path('contact/', core_views.contact, name='contact'),
    path('faqs/', core_views.faqs, name='faqs'),
    path('newsletter-form/', core_views.newsletter_form, name='newsletter_form'),
    path('subscribe/', core_views.subscribe, name='subscribe'),
    
    # Blog/News
    path('news/', core_views.blog_list, name='blog_list'),
    path('news/<slug:slug>/', core_views.blog_detail, name='blog_detail'),
    
    # Counties
    path('counties/', core_views.counties, name='counties'),
    path('counties/map/', core_views.county_map, name='county_map'),
    path('counties/<slug:slug>/', core_views.county_detail, name='county_detail'),
    # Aspirants App
    path('aspirants/', include('aspirants.urls')),

    
    # Legal Pages
    path('privacy-policy/', core_views.privacy_policy, name='privacy_policy'),
    path('terms-of-service/', core_views.terms_of_service, name='terms_of_service'),
    path('cookie-policy/', core_views.cookie_policy, name='cookie_policy'),
    path('tribes/', core_views.tribes, name='tribes'),
    path('tribes/<str:slug>/', core_views.tribe_detail, name='tribe_detail'),
    
    # 3rd Party
    path("ckeditor5/", include('django_ckeditor_5.urls')),
    
    # API with versioning
    path('api/v1/', include('core.api.urls')),
]

from django.conf import settings
from django.conf.urls.static import static
from django.contrib.admin.views.decorators import staff_member_required

# API Documentation (staff-only to avoid exposing API structure)
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns += [
    # API Documentation - staff-only to reduce information disclosure
    path('api/schema/', staff_member_required(SpectacularAPIView.as_view()), name='schema'),
    path('api/docs/', staff_member_required(SpectacularSwaggerView.as_view(url_name='schema')), name='swagger-ui'),
    path('api/redoc/', staff_member_required(SpectacularRedocView.as_view(url_name='schema')), name='redoc'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += [
        path('seed-members-cloud/', user_views.seed_members_view, name='seed_members_cloud'),
    ]
