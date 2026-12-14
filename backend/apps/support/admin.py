from pathlib import PurePath

from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.conf import settings

from .models import (
    CallTranscript,
    KnowledgeDocument,
    SupportConversation,
    SupportMessage,
    SupportRequest,
    VoiceCall,
)
from .services import SupportServiceUnavailable, send_whatsapp_text


class SupportMessageInline(admin.TabularInline):
    model = SupportMessage
    extra = 0
    can_delete = False
    readonly_fields = [
        'role',
        'content',
        'provider_message_id',
        'delivery_status',
        'created_at',
    ]

    def has_add_permission(self, request, obj=None):
        return False


class CallTranscriptInline(admin.TabularInline):
    model = CallTranscript
    extra = 0
    can_delete = False
    readonly_fields = ['speaker', 'content', 'created_at']

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(SupportConversation)
class SupportConversationAdmin(admin.ModelAdmin):
    list_display = ['id', 'channel', 'contact_name', 'status', 'user', 'updated_at']
    list_filter = ['channel', 'status', 'updated_at']
    search_fields = ['id', 'contact_name', 'external_contact_id', 'user__email']
    readonly_fields = ['id', 'created_at', 'updated_at']
    inlines = [SupportMessageInline]
    ordering = ['-updated_at']


@admin.register(SupportMessage)
class SupportMessageAdmin(admin.ModelAdmin):
    list_display = ['conversation', 'role', 'delivery_status', 'created_at']
    list_filter = ['role', 'delivery_status', 'created_at']
    search_fields = ['content', 'provider_message_id', 'conversation__external_contact_id']
    readonly_fields = ['provider_message_id', 'delivery_status', 'created_at']
    fields = ['conversation', 'role', 'content', 'provider_message_id', 'delivery_status', 'created_at']
    autocomplete_fields = ['conversation']

    def save_model(self, request, obj, form, change):
        should_send = not change and obj.role == SupportMessage.Role.HUMAN
        super().save_model(request, obj, form, change)
        if not should_send:
            return

        try:
            if obj.conversation.channel == SupportConversation.Channel.WHATSAPP:
                obj.provider_message_id = send_whatsapp_text(
                    obj.conversation.external_contact_id,
                    obj.content,
                )
            else:
                recipient = (
                    obj.conversation.support_requests
                    .exclude(customer_email='')
                    .values_list('customer_email', flat=True)
                    .first()
                )
                if not recipient and obj.conversation.user_id:
                    recipient = obj.conversation.user.email
                if not recipient:
                    raise ValidationError(
                        'This conversation has no email address for a human reply.'
                    )
                send_mail(
                    subject=f'Repohaus support: {obj.conversation.pk}',
                    message=obj.content,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[recipient],
                    fail_silently=False,
                )
            obj.delivery_status = SupportMessage.DeliveryStatus.SENT
            obj.save(update_fields=['provider_message_id', 'delivery_status'])
        except SupportServiceUnavailable as error:
            obj.delivery_status = SupportMessage.DeliveryStatus.FAILED
            obj.save(update_fields=['delivery_status'])
            raise ValidationError(str(error)) from error


@admin.register(SupportRequest)
class SupportRequestAdmin(admin.ModelAdmin):
    list_display = [
        'subject',
        'customer_name',
        'customer_email',
        'status',
        'assigned_to',
        'created_at',
    ]
    list_filter = ['status', 'created_at']
    search_fields = ['customer_name', 'customer_email', 'customer_phone', 'subject', 'details']
    readonly_fields = ['consented_at', 'created_at', 'updated_at']
    autocomplete_fields = ['assigned_to', 'conversation']
    list_editable = ['status', 'assigned_to']


@admin.register(VoiceCall)
class VoiceCallAdmin(admin.ModelAdmin):
    list_display = ['id', 'conversation', 'status', 'transcript_consent', 'started_at', 'ended_at']
    list_filter = ['status', 'transcript_consent', 'started_at']
    readonly_fields = ['id', 'provider_session_id', 'started_at', 'ended_at']
    inlines = [CallTranscriptInline]


class KnowledgeDocumentForm(forms.ModelForm):
    source_file = forms.FileField(
        required=False,
        help_text='Upload a UTF-8 .txt or .md file (maximum 100 KB). Its contents are stored in this database entry.',
    )

    class Meta:
        model = KnowledgeDocument
        fields = ['title', 'content', 'is_published']

    def clean_source_file(self):
        source_file = self.cleaned_data.get('source_file')
        if not source_file:
            return None
        suffix = PurePath(source_file.name).suffix.lower()
        if suffix not in {'.txt', '.md'}:
            raise ValidationError('Only plain-text .txt and .md documents are supported.')
        if source_file.size > 100 * 1024:
            raise ValidationError('Knowledge documents must be 100 KB or smaller.')
        try:
            content = source_file.read().decode('utf-8')
        except UnicodeDecodeError as error:
            raise ValidationError('The knowledge document must use UTF-8 text encoding.') from error
        if len(content) > 20000:
            raise ValidationError('Knowledge documents are limited to 20,000 characters.')
        self.cleaned_data['uploaded_content'] = content
        return source_file


@admin.register(KnowledgeDocument)
class KnowledgeDocumentAdmin(admin.ModelAdmin):
    form = KnowledgeDocumentForm
    list_display = ['title', 'source_file_name', 'is_published', 'updated_at']
    list_filter = ['is_published', 'updated_at']
    search_fields = ['title', 'content', 'source_file_name']
    readonly_fields = ['source_file_name', 'created_at', 'updated_at']
    fields = ['title', 'content', 'source_file', 'source_file_name', 'is_published', 'created_at', 'updated_at']

    def save_model(self, request, obj, form, change):
        source_file = form.cleaned_data.get('source_file')
        if source_file:
            obj.content = form.cleaned_data['uploaded_content']
            obj.source_file_name = PurePath(source_file.name).name[:255]
        obj.full_clean()
        super().save_model(request, obj, form, change)
