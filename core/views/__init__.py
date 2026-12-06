"""
Core app views package. Re-exports all view functions so that
`from core import views` and `from core.views import home` continue to work.
"""
from .pages import (
    home,
    about,
    manifesto,
    manifesto_detail,
    manifesto_list,
    gallery,
    leader_detail,
    events,
    download_gate_pass,
    check_gate_pass_status,
    resources,
    cannabis_country_detail,
    blog_list,
    blog_detail,
)
from .county_views import counties, county_map, county_detail
from .legal_views import (
    privacy_policy,
    terms_of_service,
    cookie_policy,
    land,
    labour,
    dignity,
)
from .tribe_views import tribes, tribe_detail
from .dashboard_views import dashboard, dashboard_callback
from .contact_views import contact, newsletter_form, subscribe

__all__ = [
    'home',
    'about',
    'manifesto',
    'manifesto_detail',
    'manifesto_list',
    'gallery',
    'leader_detail',
    'events',
    'download_gate_pass',
    'check_gate_pass_status',
    'resources',
    'dashboard',
    'dashboard_callback',
    'cannabis_country_detail',
    'contact',
    'newsletter_form',
    'subscribe',
    'blog_list',
    'blog_detail',
    'counties',
    'county_map',
    'county_detail',
    'privacy_policy',
    'terms_of_service',
    'cookie_policy',
    'land',
    'labour',
    'dignity',
    'tribes',
    'tribe_detail',
]
