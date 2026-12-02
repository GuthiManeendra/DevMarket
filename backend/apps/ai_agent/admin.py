from django.contrib import admin

from .models import AgentLead


@admin.register(AgentLead)
class AgentLeadAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'lead_type', 'budget', 'status', 'created_at']
    list_filter = ['lead_type', 'status', 'created_at']
    search_fields = ['name', 'email', 'phone', 'product', 'requirements']
    readonly_fields = ['created_at']
    ordering = ['-created_at']
