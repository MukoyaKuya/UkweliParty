"""Admin navigation, branding and rich text editor configuration."""

from django.templatetags.static import static
from django.urls import reverse_lazy

UNFOLD = {
    "LOGIN": {"form": "core.views.editorial_login.SuperAdminLoginForm"},
    "SITE_TITLE": "UKWELI PARTY",
    "SITE_HEADER": "UKWELI PARTY",
    "SITE_URL": "/",
    "DASHBOARD_CALLBACK": "core.views.dashboard_callback",
    # Site Logo
    "SITE_LOGO": lambda request: static("images/logo.png"),
    # Theme: Ukweli Party Emerald Green & Deep Forest Ink
    "COLORS": {
        "primary": {
            "50": "236 253 245",
            "100": "209 250 229",
            "200": "167 243 208",
            "300": "110 231 183",
            "400": "52 211 153",
            "500": "17 178 75",  # Ukweli Brand Green (#11B24B)
            "600": "11 122 51",  # Deep Ukweli Green (#0B7A33)
            "700": "6 95 70",
            "800": "6 78 59",
            "900": "10 34 24",  # Deep Forest Ink (#0A2218)
            "950": "4 20 14",
        },
    },
    "THEME": "dark",
    # Custom CSS
    "STYLES": [
        lambda request: static("css/admin_custom.css"),
        lambda request: static("css/resource-admin.css"),
    ],
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {
                "title": "Navigation",
                "separator": True,
                "items": [
                    {
                        "title": "Dashboard",
                        "icon": "dashboard",
                        "link": reverse_lazy("admin:index"),
                    },
                    {
                        "title": "View Site",
                        "icon": "public",
                        "link": "/",
                        "new_tab": True,
                    },
                    {
                        "title": "Analytics",
                        "icon": "analytics",
                        "link": "/analytics/",
                    },
                    {
                        "title": "MasterCheck",
                        "icon": "bug_report",
                        "link": "/mastercheck/",
                    },
                ],
            },
            {
                "title": "Content Management",
                "separator": True,
                "items": [
                    {
                        "title": "Home Structure",
                        "icon": "view_agenda",
                        "link": reverse_lazy("home_structure"),
                        "permission": lambda request: request.user.is_superuser,
                    },
                    {
                        "title": "Blog Posts",
                        "icon": "article",
                        "link": reverse_lazy("admin:core_blogpost_changelist"),
                    },
                    {
                        "title": "Page Content",
                        "icon": "description",
                        "link": reverse_lazy("admin:core_pagecontent_changelist"),
                    },
                    {
                        "title": "Gallery",
                        "icon": "collections",
                        "link": reverse_lazy("admin:core_gallerypost_changelist"),
                    },
                    {
                        "title": "Manifesto",
                        "icon": "menu_book",
                        "link": reverse_lazy("admin:core_manifestoitem_changelist"),
                    },
                    {
                        "title": "Home Videos",
                        "icon": "videocam",
                        "link": reverse_lazy("admin:core_homevideo_changelist"),
                    },
                    {
                        "title": "Carousel Images",
                        "icon": "view_carousel",
                        "link": reverse_lazy("admin:core_carouselimage_changelist"),
                    },
                    {
                        "title": "Floating Images",
                        "icon": "image",
                        "link": reverse_lazy("admin:core_floatingimage_changelist"),
                    },
                    {
                        "title": "Resources",
                        "icon": "folder",
                        "link": reverse_lazy("admin:core_resource_changelist"),
                    },
                ],
            },
            {
                "title": "People & Party",
                "separator": True,
                "items": [
                    {
                        "title": "Leaders",
                        "icon": "groups",
                        "link": reverse_lazy("admin:core_leader_changelist"),
                    },
                    {
                        "title": "Leadership Roles",
                        "icon": "badge",
                        "link": reverse_lazy(
                            "admin:aspirants_leadershiprole_changelist"
                        ),
                    },
                    {
                        "title": "Aspirants",
                        "icon": "person_search",
                        "link": reverse_lazy("admin:aspirants_aspirant_changelist"),
                    },
                    {
                        "title": "Aspirant Applications",
                        "icon": "how_to_reg",
                        "link": reverse_lazy(
                            "admin:aspirants_aspirantregistration_changelist"
                        ),
                    },
                    {
                        "title": "Members",
                        "icon": "person",
                        "link": reverse_lazy("admin:users_member_changelist"),
                    },
                    {
                        "title": "Coordinators (Applicants)",
                        "icon": "assignment_ind",
                        "link": reverse_lazy(
                            "admin:users_coordinatorapplicant_changelist"
                        ),
                    },
                    {
                        "title": "Constituencies",
                        "icon": "map",
                        "link": reverse_lazy("admin:core_constituency_changelist"),
                    },
                    {
                        "title": "Counties",
                        "icon": "location_on",
                        "link": reverse_lazy("admin:core_county_changelist"),
                    },
                ],
            },
            {
                "title": "Commerce",
                "separator": True,
                "items": [
                    {
                        "title": "Shop",
                        "icon": "storefront",
                        "link": reverse_lazy("commerce_shop_dashboard"),
                    },
                ],
            },
            {
                "title": "Operations & Finance",
                "separator": True,
                "items": [
                    {
                        "title": "Events",
                        "icon": "event",
                        "link": reverse_lazy("admin:core_event_changelist"),
                    },
                    {
                        "title": "Gate Passes",
                        "icon": "qr_code",
                        "link": reverse_lazy("admin:core_gatepass_changelist"),
                    },
                    {
                        "title": "Donations",
                        "icon": "paid",
                        "link": reverse_lazy("admin:finance_donation_changelist"),
                    },
                ],
            },
            {
                "title": "System & Settings",
                "separator": True,
                "items": [
                    {
                        "title": "Edit Website Text",
                        "icon": "edit_note",
                        "link": reverse_lazy("admin:core_sitesettings_copy"),
                        "permission": lambda request: request.user.has_perm(
                            "core.change_sitesettings"
                        ),
                    },
                    {
                        "title": "Site Settings & Logo",
                        "icon": "settings",
                        "link": reverse_lazy(
                            "admin:core_sitesettings_change", args=[1]
                        ),
                    },
                    {
                        "title": "Users & Groups",
                        "icon": "settings_accessibility",
                        "link": reverse_lazy("admin:auth_user_changelist"),
                    },
                    {
                        "title": "Contact Messages",
                        "icon": "mail",
                        "link": reverse_lazy("admin:core_contactmessage_changelist"),
                    },
                    {
                        "title": "Newsletter Subscribers",
                        "icon": "forward_to_inbox",
                        "link": reverse_lazy(
                            "admin:core_newslettersubscriber_changelist"
                        ),
                    },
                ],
            },
        ],
    },
}

_SUPER_ADMIN_SIDEBAR = UNFOLD["SIDEBAR"]


def admin_sidebar(request):
    if request.user.is_superuser:
        return _SUPER_ADMIN_SIDEBAR
    return {
        "show_search": False,
        "show_all_applications": False,
        "navigation": [{
            "title": "Editorial",
            "items": [
                {"title": "Dashboard", "icon": "dashboard", "link": reverse_lazy("admin:index")},
                {"title": "Newswire", "icon": "article", "link": reverse_lazy("admin:core_blogpost_changelist")},
                {"title": "View Newswire", "icon": "public", "link": reverse_lazy("blog_list")},
            ],
        }],
    }


UNFOLD["SIDEBAR"] = admin_sidebar

# CKEditor 5 Configuration
CKEDITOR_5_CONFIGS = {
    "default": {
        "toolbar": [
            "heading",
            "|",
            "bold",
            "italic",
            "link",
            "bulletedList",
            "numberedList",
            "blockQuote",
            "imageUpload",
        ],
    },
    "extends": {
        "blockToolbar": [
            "paragraph",
            "heading1",
            "heading2",
            "heading3",
            "|",
            "bulletedList",
            "numberedList",
            "|",
            "blockQuote",
        ],
        "toolbar": [
            "heading",
            "|",
            "outdent",
            "indent",
            "|",
            "bold",
            "italic",
            "link",
            "underline",
            "strikethrough",
            "code",
            "subscript",
            "superscript",
            "highlight",
            "|",
            "codeBlock",
            "sourceEditing",
            "insertImage",
            "bulletedList",
            "numberedList",
            "todoList",
            "|",
            "blockQuote",
            "imageUpload",
            "|",
            "fontSize",
            "fontFamily",
            "fontColor",
            "fontBackgroundColor",
            "mediaEmbed",
            "removeFormat",
            "insertTable",
        ],
        "image": {
            "toolbar": [
                "imageTextAlternative",
                "|",
                "imageStyle:alignLeft",
                "imageStyle:alignCenter",
                "imageStyle:alignRight",
                "imageStyle:full",
                "imageStyle:side",
                "|",
            ],
            "styles": [
                "full",
                "side",
                "alignLeft",
                "alignCenter",
                "alignRight",
            ],
        },
        "table": {
            "contentToolbar": [
                "tableColumn",
                "tableRow",
                "mergeTableCells",
                "tableProperties",
                "tableCellProperties",
            ],
            "tableProperties": {
                "borderColors": "hsl(0, 0%, 0%)",
                "backgroundColors": "hsl(0, 0%, 0%)",
            },
            "tableCellProperties": {
                "borderColors": "hsl(0, 0%, 0%)",
                "backgroundColors": "hsl(0, 0%, 0%)",
            },
        },
        "heading": {
            "options": [
                {
                    "model": "paragraph",
                    "title": "Paragraph",
                    "class": "ck-heading_paragraph",
                },
                {
                    "model": "heading1",
                    "view": "h1",
                    "title": "Heading 1",
                    "class": "ck-heading_heading1",
                },
                {
                    "model": "heading2",
                    "view": "h2",
                    "title": "Heading 2",
                    "class": "ck-heading_heading2",
                },
                {
                    "model": "heading3",
                    "view": "h3",
                    "title": "Heading 3",
                    "class": "ck-heading_heading3",
                },
            ]
        },
    },
    "list": {
        "properties": {
            "styles": "true",
            "startIndex": "true",
            "reversed": "true",
        }
    },
}
