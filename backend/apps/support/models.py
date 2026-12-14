import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class SupportConversation(models.Model):
    class Channel(models.TextChoices):
        WEB = 'web', 'Website'
        WHATSAPP = 'whatsapp', 'WhatsApp'

    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        WAITING_HUMAN = 'waiting_human', 'Waiting for human'
        RESOLVED = 'resolved', 'Resolved'
        CLOSED = 'closed', 'Closed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    channel = models.CharField(max_length=12, choices=Channel.choices)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='support_conversations',
    )
    external_contact_id = models.CharField(max_length=200, blank=True)
    contact_name = models.CharField(max_length=150, blank=True)
    access_token_hash = models.CharField(max_length=128, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['channel', 'status', 'updated_at'], name='sup_conv_status_upd'),
            models.Index(fields=['user', 'updated_at'], name='sup_conv_user_upd'),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['channel', 'external_contact_id'],
                condition=Q(channel='whatsapp'),
                name='sup_wa_contact_uniq',
            ),
        ]

    def __str__(self):
        return f'{self.get_channel_display()} support conversation {self.pk}'


class SupportMessage(models.Model):
    class Role(models.TextChoices):
        CUSTOMER = 'customer', 'Customer'
        ASSISTANT = 'assistant', 'AI assistant'
        HUMAN = 'human', 'Human representative'
        SYSTEM = 'system', 'System'

    class DeliveryStatus(models.TextChoices):
        RECEIVED = 'received', 'Received'
        PENDING = 'pending', 'Pending'
        SENT = 'sent', 'Sent'
        DELIVERED = 'delivered', 'Delivered'
        READ = 'read', 'Read'
        FAILED = 'failed', 'Failed'

    conversation = models.ForeignKey(
        SupportConversation,
        on_delete=models.CASCADE,
        related_name='messages',
    )
    role = models.CharField(max_length=12, choices=Role.choices)
    content = models.TextField(max_length=5000)
    provider_message_id = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True,
    )
    in_reply_to = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='replies',
    )
    delivery_status = models.CharField(
        max_length=12,
        choices=DeliveryStatus.choices,
        default=DeliveryStatus.RECEIVED,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'pk']
        indexes = [
            models.Index(fields=['conversation', 'created_at'], name='sup_msg_conv_created'),
            models.Index(fields=['delivery_status', 'created_at'], name='sup_msg_delivery_created'),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['in_reply_to'],
                condition=Q(in_reply_to__isnull=False),
                name='sup_msg_one_reply_per_msg',
            ),
        ]

    def __str__(self):
        return f'{self.get_role_display()} message in {self.conversation_id}'


class SupportRequest(models.Model):
    class Status(models.TextChoices):
        NEW = 'new', 'New'
        ASSIGNED = 'assigned', 'Assigned'
        IN_PROGRESS = 'in_progress', 'In progress'
        RESOLVED = 'resolved', 'Resolved'
        CLOSED = 'closed', 'Closed'

    conversation = models.ForeignKey(
        SupportConversation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='support_requests',
    )
    customer_name = models.CharField(max_length=150)
    customer_email = models.EmailField(blank=True)
    customer_phone = models.CharField(max_length=40, blank=True)
    subject = models.CharField(max_length=180)
    details = models.TextField(max_length=3000)
    consented_at = models.DateTimeField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_support_requests',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at'], name='sup_req_status_created'),
            models.Index(fields=['customer_email', 'created_at'], name='sup_req_email_created'),
        ]

    def __str__(self):
        return f'{self.subject} — {self.customer_name}'


class VoiceCall(models.Model):
    class Status(models.TextChoices):
        STARTING = 'starting', 'Starting'
        ACTIVE = 'active', 'Active'
        COMPLETED = 'completed', 'Completed'
        FAILED = 'failed', 'Failed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        SupportConversation,
        on_delete=models.CASCADE,
        related_name='voice_calls',
    )
    provider_session_id = models.CharField(max_length=160, blank=True)
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.STARTING,
    )
    transcript_consent = models.BooleanField(default=False)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f'Voice support call {self.pk} ({self.get_status_display()})'


class CallTranscript(models.Model):
    class Speaker(models.TextChoices):
        CUSTOMER = 'customer', 'Customer'
        ASSISTANT = 'assistant', 'AI assistant'

    voice_call = models.ForeignKey(
        VoiceCall,
        on_delete=models.CASCADE,
        related_name='transcript_entries',
    )
    speaker = models.CharField(max_length=12, choices=Speaker.choices)
    content = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'pk']

    def __str__(self):
        return f'{self.get_speaker_display()} transcript for {self.voice_call_id}'


class KnowledgeDocument(models.Model):
    title = models.CharField(max_length=180)
    content = models.TextField()
    source_file_name = models.CharField(max_length=255, blank=True)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['title']

    def clean(self):
        if self.is_published and not self.content.strip():
            raise ValidationError({'content': 'Published knowledge must include content.'})
        if len(self.content) > 20000:
            raise ValidationError({'content': 'Knowledge entries are limited to 20,000 characters.'})

    def __str__(self):
        return self.title
