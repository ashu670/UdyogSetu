from django.contrib import admin
from .models import ComplianceTask

@admin.register(ComplianceTask)
class ComplianceTaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'enterprise', 'authority', 'frequency', 'due_date', 'status')
    list_filter = ('status', 'frequency')
    search_fields = ('title', 'authority', 'enterprise__enterprise_name')
