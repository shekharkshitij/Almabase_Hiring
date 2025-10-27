from django.db import models
from app.models import TimeStampModelMixin
from django.conf import settings
import uuid

class Interaction(TimeStampModelMixin):
    INTERACTION_TYPES = [
        ('CALL', 'Call'),
        ('MESSAGE', 'Message'),
        ('SPAM_REPORT', 'Spam Report'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    initiator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='initiated_interactions')
    receiver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='received_interactions')
    interaction_type = models.CharField(max_length=20, choices=INTERACTION_TYPES)
    timestamp = models.DateTimeField(auto_now_add=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['interaction_type']),
            models.Index(fields=['timestamp']),
        ]
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.initiator} → {self.receiver} ({self.interaction_type})"
