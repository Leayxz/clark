import uuid
from django.db import models


class User(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    email = models.EmailField(unique=True)
    hashed_password = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    trial_started_at = models.DateTimeField(blank=True, null=True)
    trial_ends_at = models.DateTimeField(blank=True, db_index=True, null=True)
    founder = models.BooleanField(default=False)
    founder_expires_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = "user"
