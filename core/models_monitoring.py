import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class ErrorIssue(models.Model):
    """Grouped error/log issue — analogous to a Sentry Issue."""

    LEVEL_CHOICES = [
        ("critical", "Critical"),
        ("error", "Error"),
        ("warning", "Warning"),
        ("info", "Info"),
    ]

    STATUS_CHOICES = [
        ("unresolved", "Unresolved"),
        ("resolved", "Resolved"),
        ("ignored", "Ignored"),
    ]

    fingerprint = models.CharField(max_length=64, unique=True, db_index=True)
    level = models.CharField(max_length=16, choices=LEVEL_CHOICES, default="error", db_index=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="unresolved", db_index=True)

    exception_type = models.CharField(max_length=255)
    message = models.TextField(blank=True)
    culprit = models.CharField(max_length=300, blank=True, help_text="File, line, and function where the issue originated")

    first_seen = models.DateTimeField(default=timezone.now, db_index=True)
    last_seen = models.DateTimeField(default=timezone.now, db_index=True)
    occurrence_count = models.PositiveIntegerField(default=1)

    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="resolved_error_issues",
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-last_seen"]
        verbose_name = "MasterCheck Issue"
        verbose_name_plural = "MasterCheck Issues"

    def __str__(self):
        return f"[{self.level.upper()}] {self.exception_type}: {self.message[:80]}"

    def mark_resolved(self, user=None):
        self.status = "resolved"
        self.resolved_at = timezone.now()
        self.resolved_by = user if (user and user.is_authenticated) else None
        self.save(update_fields=["status", "resolved_at", "resolved_by"])

    def mark_ignored(self):
        self.status = "ignored"
        self.save(update_fields=["status"])

    def mark_unresolved(self):
        self.status = "unresolved"
        self.resolved_at = None
        self.resolved_by = None
        self.save(update_fields=["status", "resolved_at", "resolved_by"])


class ErrorEvent(models.Model):
    """Individual occurrence of an ErrorIssue with scrubbed request context & traceback."""

    issue = models.ForeignKey(ErrorIssue, related_name="events", on_delete=models.CASCADE)
    event_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)

    method = models.CharField(max_length=16, blank=True)
    path = models.CharField(max_length=500, blank=True)
    query_string = models.TextField(blank=True)
    status_code = models.PositiveSmallIntegerField(default=500)

    traceback = models.TextField(blank=True)
    frames = models.JSONField(default=list, blank=True)
    request_headers = models.JSONField(default=dict, blank=True)
    request_data = models.JSONField(default=dict, blank=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="error_events",
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=300, blank=True)
    release = models.CharField(max_length=64, blank=True)
    extra = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-timestamp"]
        verbose_name = "MasterCheck Event"
        verbose_name_plural = "MasterCheck Events"

    def __str__(self):
        return f"{self.issue.exception_type} @ {self.path or 'system'} ({self.timestamp:%Y-%m-%d %H:%M})"
