from django.contrib.auth import get_user_model
from django.http import Http404
from django.test import Client, RequestFactory, TestCase

from core.middleware import ErrorMonitoringMiddleware
from core.models_monitoring import ErrorEvent, ErrorIssue
from core.monitoring import capture_exception, capture_message, get_system_health


class MasterCheckEngineTests(TestCase):
    def setUp(self):
        self.rf = RequestFactory()

    def _trigger_value_error(self):
        try:
            raise ValueError("Invalid constituency code")
        except ValueError as exc:
            return exc

    def test_identical_exceptions_group_into_single_issue(self):
        req = self.rf.get("/counties/test/")
        e1 = capture_exception(self._trigger_value_error(), request=req)
        e2 = capture_exception(self._trigger_value_error(), request=req)

        self.assertIsNotNone(e1)
        self.assertEqual(e1.issue_id, e2.issue_id)
        self.assertEqual(ErrorIssue.objects.count(), 1)
        self.assertEqual(ErrorEvent.objects.count(), 2)
        issue = ErrorIssue.objects.get()
        self.assertEqual(issue.occurrence_count, 2)
        self.assertIn("tests_mastercheck.py", issue.culprit)

    def test_resolved_issue_auto_reopens_on_regression(self):
        ev = capture_exception(self._trigger_value_error())
        issue = ev.issue
        issue.mark_resolved()
        issue.refresh_from_db()
        self.assertEqual(issue.status, "resolved")

        # Same error fires again -> must reopen automatically
        capture_exception(self._trigger_value_error())
        issue.refresh_from_db()
        self.assertEqual(issue.status, "unresolved")
        self.assertEqual(issue.occurrence_count, 2)

    def test_sensitive_post_and_extra_data_are_scrubbed(self):
        req = self.rf.post(
            "/join/",
            data={
                "name": "Wanjiku",
                "password": "super-secret-password",
                "csrfmiddlewaretoken": "abc123token",
                "mpesa_pin": "1234",
            },
            HTTP_COOKIE="sessionid=secretcookie",
            HTTP_AUTHORIZATION="Bearer secretjwt",
        )
        ev = capture_exception(
            self._trigger_value_error(),
            request=req,
            extra={"api_key": "sk-live-123", "safe_note": "ok"},
        )
        self.assertEqual(ev.request_data, {})
        self.assertNotIn("HTTP_COOKIE", ev.request_headers)
        self.assertNotIn("HTTP_AUTHORIZATION", ev.request_headers)
        self.assertEqual(ev.extra["api_key"], "[REDACTED]")
        self.assertEqual(ev.extra["safe_note"], "ok")

    def test_request_secrets_do_not_reach_persisted_events(self):
        from types import SimpleNamespace

        req = self.rf.get("/resume/private-value/?token=private-value",
                          HTTP_REFERER="https://example.org/private-value",
                          HTTP_HX_CURRENT_URL="/private-value", HTTP_X_FORWARDED_FOR="192.0.2.1")
        req.resolver_match = SimpleNamespace(route="resume/<str:token>/")
        event = capture_exception(ValueError("private-value"), request=req)
        event.refresh_from_db()
        self.assertEqual(event.path, "/resume/<str:token>/")
        self.assertEqual(event.query_string, "")
        self.assertIsNone(event.ip_address)
        self.assertNotIn("private-value", str(ErrorEvent.objects.values().get()))
        self.assertNotIn("private-value", str(ErrorIssue.objects.values().get()))

    def test_monitoring_failure_preserves_original_error(self):
        from unittest.mock import patch

        with patch.object(ErrorIssue.objects, "get_or_create", side_effect=RuntimeError("private-value")):
            with self.assertLogs("core.monitoring") as logs:
                self.assertIsNone(capture_exception(self._trigger_value_error()))
        self.assertNotIn("private-value", str(logs.output))

    def test_capture_message_and_middleware_filtering(self):
        ev = capture_message("M-Pesa callback timeout", level="warning", culprit="finance/views.py")
        self.assertIsNotNone(ev)
        self.assertEqual(ev.issue.level, "warning")

        mw = ErrorMonitoringMiddleware(lambda r: None)
        req = self.rf.get("/missing-page/")
        mw.process_exception(req, Http404("Not found"))
        # 404 should not create a new error issue
        self.assertEqual(ErrorIssue.objects.filter(exception_type="Http404").count(), 0)

        mw.process_exception(req, self._trigger_value_error())
        self.assertEqual(ErrorIssue.objects.filter(exception_type="ValueError").count(), 1)

    def test_system_health_returns_checks(self):
        checks = get_system_health()
        names = {c["name"] for c in checks}
        self.assertIn("Database", names)
        self.assertIn("Self-Hosted Oswald Font", names)


class MasterCheckViewsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_superuser("mc_admin", "mc@example.com", "StrongPass123!")
        self.client = Client()

    def test_anonymous_user_redirected_from_mastercheck(self):
        resp = self.client.get("/mastercheck/")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/admin/login/", resp["Location"])

    def test_staff_dashboard_test_error_and_resolve_workflow(self):
        self.client.force_login(self.staff)

        dash = self.client.get("/mastercheck/")
        self.assertEqual(dash.status_code, 200)
        self.assertIn("MASTERCHECK", dash.content.decode())

        # Trigger diagnostic test error
        test_resp = self.client.post("/mastercheck/test-error/", follow=True)
        self.assertEqual(test_resp.status_code, 200)
        issue = ErrorIssue.objects.get()
        self.assertEqual(issue.exception_type, "RuntimeError")
        self.assertIn("Full Python Traceback", test_resp.content.decode())

        # Save notes + resolve + reopen
        self.client.post(f"/mastercheck/issue/{issue.pk}/action/", {"action": "save_notes", "notes": "Verified fix"})
        self.client.post(f"/mastercheck/issue/{issue.pk}/action/", {"action": "resolve"})
        issue.refresh_from_db()
        self.assertEqual(issue.status, "resolved")
        self.assertEqual(issue.notes, "Verified fix")

        self.client.post(f"/mastercheck/issue/{issue.pk}/action/", {"action": "reopen"})
        issue.refresh_from_db()
        self.assertEqual(issue.status, "unresolved")

        # Unfold Admin table also renders cleanly
        admin_resp = self.client.get("/admin/core/errorissue/")
        self.assertEqual(admin_resp.status_code, 200)
