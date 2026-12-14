from django.db import models


class AgentLead(models.Model):
    class LeadType(models.TextChoices):
        PROJECT = 'project', 'Start a project'
        PURCHASE = 'purchase', 'Product purchase'
        PORTFOLIO = 'portfolio', 'Portfolio inquiry'

    lead_type = models.CharField(max_length=20, choices=LeadType.choices)
    name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    company = models.CharField(max_length=180, blank=True)
    service_required = models.CharField(max_length=180, blank=True)
    project_description = models.TextField(max_length=2000, blank=True)
    requirements = models.TextField(max_length=5000)
    budget = models.CharField(max_length=120, blank=True)
    timeline = models.CharField(max_length=120, blank=True)
    product = models.CharField(max_length=220, blank=True)
    privacy_consent = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        choices=[
            ('new', 'New'),
            ('in_progress', 'In progress'),
            ('contacted', 'Contacted'),
            ('closed', 'Closed'),
        ],
        default='new',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'AI assistant lead'
        verbose_name_plural = 'AI assistant leads'

    def __str__(self):
        return f'{self.name} — {self.get_lead_type_display()}'
