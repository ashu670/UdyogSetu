from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from accounts.models import EnterpriseProfile
from approvals.models import CommonApplication, DepartmentSubApplication, LicenseType
from compliance.models import ComplianceTask
from grievances.models import DocumentItem, GrievanceTicket
from schemes.models import GovernmentScheme, SchemeApplication
from udyogsetu.mixins import get_user_role


def home(request):
    stats = {
        'departments_count': 6,
        'licenses_count': LicenseType.objects.count(),
        'schemes_count': GovernmentScheme.objects.filter(is_active=True).count(),
        'applications_count': CommonApplication.objects.count(),
    }
    return render(request, 'home.html', {'stats': stats})


@login_required
def dashboard(request):
    role = get_user_role(request.user)
    profile = getattr(request.user, 'profile', None)

    if role == 'officer' and profile and profile.department:
        subapps = DepartmentSubApplication.objects.filter(
            department=profile.department
        ).select_related('caf', 'caf__enterprise', 'license_type')
        context = {
            'role': role,
            'department': profile.department,
            'pending_count': subapps.filter(status__in=['submitted', 'under_review']).count(),
            'query_count': subapps.filter(status='query_raised').count(),
            'approved_count': subapps.filter(status='approved').count(),
            'overdue_count': sum(1 for s in subapps if s.is_sla_overdue),
            'recent_subapps': subapps[:8],
            'open_grievances': GrievanceTicket.objects.exclude(status='resolved').count(),
        }
        return render(request, 'dashboard_officer.html', context)

    if role == 'admin':
        subapps = DepartmentSubApplication.objects.select_related('caf', 'department', 'license_type')
        context = {
            'role': role,
            'total_enterprises': EnterpriseProfile.objects.count(),
            'total_cafs': CommonApplication.objects.count(),
            'pending_subapps': subapps.filter(status__in=['submitted', 'under_review', 'query_raised']).count(),
            'overdue_subapps': sum(1 for s in subapps if s.is_sla_overdue),
            'active_schemes': GovernmentScheme.objects.filter(is_active=True).count(),
            'open_grievances': GrievanceTicket.objects.exclude(status='resolved').count(),
            'recent_cafs': CommonApplication.objects.select_related('enterprise')[:6],
            'recent_grievances': GrievanceTicket.objects.all()[:5],
        }
        return render(request, 'dashboard_admin.html', context)

    # Default: Applicant / MSME Dashboard
    enterprises = EnterpriseProfile.objects.filter(owner=request.user)
    cafs = CommonApplication.objects.filter(applicant=request.user).select_related('enterprise')
    tasks = ComplianceTask.objects.filter(enterprise__owner=request.user)
    for t in tasks:
        if t.status != 'completed':
            synced = t.sync_status()
            if synced != t.status:
                t.status = synced
                t.save(update_fields=['status'])

    total_tasks = tasks.count()
    completed_tasks = tasks.filter(status='completed').count()
    compliance_score = round((completed_tasks / total_tasks) * 100) if total_tasks else 100

    context = {
        'role': 'applicant',
        'enterprises': enterprises,
        'cafs': cafs[:5],
        'caf_count': cafs.count(),
        'approved_nocs': DepartmentSubApplication.objects.filter(
            caf__applicant=request.user, status='approved'
        ).count(),
        'due_tasks': tasks.filter(status__in=['due_soon', 'overdue'])[:5],
        'compliance_score': compliance_score,
        'scheme_apps_count': SchemeApplication.objects.filter(applicant=request.user).count(),
        'docs_count': DocumentItem.objects.filter(owner=request.user).count(),
        'open_tickets': GrievanceTicket.objects.filter(submitted_by=request.user).exclude(status='resolved').count(),
        'today': timezone.localdate(),
    }
    return render(request, 'dashboard_applicant.html', context)

