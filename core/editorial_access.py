"""Access policy for the staff editorial workspace."""

from django.core.exceptions import PermissionDenied
from django.utils.deprecation import MiddlewareMixin

EDITORIAL_GROUP = "Editorial"

ACCOUNT_VIEWS = {"login", "logout", "password_change", "password_change_done"}
EDITORIAL_VIEWS = {
    "index",
    "core_blogpost_changelist",
    "core_blogpost_add",
    "core_blogpost_change",
    "core_blogpost_history",
}
STAFF_OPERATIONS = {"commerce_shop_dashboard", "schema", "swagger-ui", "redoc"}


def is_editorial(user):
    return (
        user.is_active
        and user.is_staff
        and not user.is_superuser
        and user.groups.filter(name=EDITORIAL_GROUP).exists()
    )


class AdminRoleMiddleware(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        match = request.resolver_match
        user = request.user
        if not match or not user.is_authenticated or user.is_superuser:
            return None

        name = match.url_name or ""
        if match.namespace == "admin":
            if name in ACCOUNT_VIEWS or (
                name in EDITORIAL_VIEWS and is_editorial(user)
            ):
                return None
            if user.is_staff:
                raise PermissionDenied
        if user.is_staff and (
            name in STAFF_OPERATIONS or name == "ck_editor_5_upload_file"
        ):
            raise PermissionDenied
        if user.is_staff and (name == "dashboard" or name.startswith("mastercheck_")):
            raise PermissionDenied
        if (
            user.is_staff
            and match.namespace == "aspirants"
            and name.startswith(
                (
                    "download_",
                    "check_aspirant_profile_status",
                    "check_aspirant_report_status",
                )
            )
            and is_editorial(user)
        ):
            raise PermissionDenied
        return None
