from django.contrib import admin
from .models import Department, LicenseType, CommonApplication, DepartmentSubApplication

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('code', 'name')
    search_fields = ('code', 'name')

@admin.register(LicenseType)
class LicenseTypeAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'department', 'stage', 'sla_days', 'statutory_fee')
    list_filter = ('department', 'stage')
    search_fields = ('code', 'name')

@admin.register(CommonApplication)
class CommonApplicationAdmin(admin.ModelAdmin):
    list_display = ('tracking_id', 'project_title', 'enterprise', 'status', 'total_fee', 'is_paid', 'created_at')
    list_filter = ('status', 'is_paid')
    search_fields = ('tracking_id', 'project_title', 'enterprise__enterprise_name')

@admin.register(DepartmentSubApplication)
class DepartmentSubApplicationAdmin(admin.ModelAdmin):
    list_display = ('sub_tracking_id', 'caf', 'department', 'license_type', 'status', 'sla_due_date')
    list_filter = ('status', 'department')
    search_fields = ('sub_tracking_id', 'caf__tracking_id')
