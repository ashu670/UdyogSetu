from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import EnterpriseProfile
from compliance.models import ComplianceTask
from udyogsetu.mixins import get_user_role, require_roles
from .forms import (
    ApplicantQueryReplyForm,
    CommonApplicationForm,
    LicenseRuleForm,
    LicenseWizardForm,
    OfficerReviewForm,
)
from .models import CommonApplication, DepartmentSubApplication, LicenseType


def license_wizard(request):
    matched = None
    total_fee = 0
    max_sla = 0
    selected_ids = []

    if request.method == 'POST':
        form = LicenseWizardForm(request.POST)
        if form.is_valid():
            sector = form.cleaned_data['sector']
            pollution = form.cleaned_data['pollution_category']
            workforce = form.cleaned_data['workforce_count']
            all_licenses = LicenseType.objects.select_related('department').all()
            matched = [lic for lic in all_licenses if lic.matches_enterprise(sector, pollution, workforce)]
            total_fee = sum(lic.statutory_fee for lic in matched)
            max_sla = max((lic.sla_days for lic in matched), default=0)
            selected_ids = [str(lic.id) for lic in matched]
    else:
        initial = {}
        if request.user.is_authenticated:
            first_ent = EnterpriseProfile.objects.filter(owner=request.user).first()
            if first_ent:
                initial = {
                    'sector': first_ent.sector,
                    'pollution_category': first_ent.pollution_category,
                    'workforce_count': first_ent.workforce_count,
                }
        form = LicenseWizardForm(initial=initial)

    return render(request, 'approvals/wizard.html', {
        'form': form,
        'matched': matched,
        'total_fee': total_fee,
        'max_sla': max_sla,
        'selected_query': ','.join(selected_ids),
    })


def _sync_subapplications(caf):
    """Creates or cleans up DepartmentSubApplication records to match CAF selected_licenses."""
    selected = list(caf.selected_licenses.select_related('department').all())
    selected_ids = {lic.id for lic in selected}
    # Remove any unselected sub-applications while CAF is editable
    caf.sub_applications.exclude(license_type_id__in=selected_ids).delete()
    for lic in selected:
        DepartmentSubApplication.objects.get_or_create(
            caf=caf,
            license_type=lic,
            defaults={
                'department': lic.department,
                'sla_due_date': timezone.localdate() + timedelta(days=lic.sla_days),
                'status': 'submitted',
            },
        )


@login_required
def caf_list(request):
    role = get_user_role(request.user)
    if role == 'admin':
        cafs = CommonApplication.objects.select_related('enterprise', 'applicant').all()
    else:
        cafs = CommonApplication.objects.filter(applicant=request.user).select_related('enterprise')
    status_filter = request.GET.get('status', '')
    if status_filter:
        cafs = cafs.filter(status=status_filter)
    return render(request, 'approvals/caf_list.html', {'cafs': cafs, 'status_filter': status_filter})


@login_required
def caf_create(request):
    if not EnterpriseProfile.objects.filter(owner=request.user).exists():
        messages.info(request, 'Please create an Enterprise KYB Profile before submitting a Common Application Form.')
        return redirect('accounts:enterprise_create')

    if request.method == 'POST':
        form = CommonApplicationForm(request.POST, user=request.user)
        if form.is_valid():
            action = request.POST.get('action', 'submit')
            with transaction.atomic():
                caf = form.save(commit=False)
                caf.applicant = request.user
                caf.status = 'draft' if action == 'draft' else 'submitted'
                caf.save()
                form.save_m2m()
                caf.recalculate_total_fee()
                if action != 'draft':
                    _sync_subapplications(caf)
            messages.success(
                request,
                f'Application {caf.tracking_id} saved as {"Draft" if action == "draft" else "Submitted"}!',
            )
            return redirect('approvals:caf_detail', pk=caf.pk)
    else:
        initial = {}
        first_ent = EnterpriseProfile.objects.filter(owner=request.user).first()
        if first_ent:
            initial['enterprise'] = first_ent.pk
            initial['site_address'] = first_ent.address
            initial['project_investment_lakhs'] = first_ent.investment_lakhs
        licenses_param = request.GET.get('licenses', '')
        if licenses_param:
            ids = [int(x) for x in licenses_param.split(',') if x.isdigit()]
            if ids:
                initial['selected_licenses'] = ids
        form = CommonApplicationForm(initial=initial, user=request.user)

    return render(request, 'approvals/caf_form.html', {'form': form, 'mode': 'New'})


@login_required
def caf_detail(request, pk):
    role = get_user_role(request.user)
    if role in ('admin', 'officer'):
        caf = get_object_or_404(CommonApplication.objects.select_related('enterprise', 'applicant'), pk=pk)
    else:
        caf = get_object_or_404(
            CommonApplication.objects.select_related('enterprise'),
            pk=pk,
            applicant=request.user,
        )
    subapps = caf.sub_applications.select_related('department', 'license_type', 'reviewed_by')
    docs = caf.supporting_documents.all()
    return render(request, 'approvals/caf_detail.html', {
        'caf': caf,
        'subapps': subapps,
        'docs': docs,
    })


@login_required
def caf_edit(request, pk):
    caf = get_object_or_404(CommonApplication, pk=pk, applicant=request.user)
    if caf.status not in ('draft', 'submitted'):
        messages.warning(request, 'Applications already in review or completed cannot be edited.')
        return redirect('approvals:caf_detail', pk=caf.pk)

    if request.method == 'POST':
        form = CommonApplicationForm(request.POST, instance=caf, user=request.user)
        if form.is_valid():
            action = request.POST.get('action', 'submit')
            with transaction.atomic():
                caf = form.save(commit=False)
                caf.status = 'draft' if action == 'draft' else 'submitted'
                caf.save()
                form.save_m2m()
                caf.recalculate_total_fee()
                if action != 'draft':
                    _sync_subapplications(caf)
            messages.success(request, f'Application {caf.tracking_id} updated.')
            return redirect('approvals:caf_detail', pk=caf.pk)
    else:
        form = CommonApplicationForm(instance=caf, user=request.user)

    return render(request, 'approvals/caf_form.html', {'form': form, 'mode': 'Edit', 'caf': caf})


@login_required
def caf_delete(request, pk):
    caf = get_object_or_404(CommonApplication, pk=pk, applicant=request.user)
    if caf.is_paid:
        messages.error(request, 'Paid applications cannot be deleted. Raise a grievance ticket for assistance.')
        return redirect('approvals:caf_detail', pk=caf.pk)
    if request.method == 'POST':
        tid = caf.tracking_id
        caf.delete()
        messages.success(request, f'Application {tid} deleted.')
        return redirect('approvals:caf_list')
    return render(request, 'confirm_delete.html', {
        'object_name': f"{caf.tracking_id} ({caf.project_title})",
        'object_type': 'Common Application Form',
        'cancel_url': 'approvals:caf_list',
    })


@login_required
def subapp_reply(request, pk):
    subapp = get_object_or_404(DepartmentSubApplication, pk=pk, caf__applicant=request.user)
    if request.method == 'POST':
        form = ApplicantQueryReplyForm(request.POST, instance=subapp)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.status = 'under_review'
            obj.save()
            messages.success(request, f'Clarification response sent for {subapp.sub_tracking_id}.')
            return redirect('approvals:caf_detail', pk=subapp.caf.pk)
    else:
        form = ApplicantQueryReplyForm(instance=subapp)
    return render(request, 'approvals/subapp_reply.html', {'form': form, 'subapp': subapp})


@login_required
def noc_certificate(request, pk):
    role = get_user_role(request.user)
    if role in ('admin', 'officer'):
        subapp = get_object_or_404(DepartmentSubApplication, pk=pk, status='approved')
    else:
        subapp = get_object_or_404(DepartmentSubApplication, pk=pk, caf__applicant=request.user, status='approved')
    return render(request, 'approvals/noc_certificate.html', {'subapp': subapp})


@require_roles('officer', 'admin')
def officer_queue(request):
    role = get_user_role(request.user)
    profile = getattr(request.user, 'profile', None)
    qs = DepartmentSubApplication.objects.select_related(
        'caf', 'caf__enterprise', 'department', 'license_type'
    )
    if role == 'officer' and profile and profile.department:
        qs = qs.filter(department=profile.department)

    status_filter = request.GET.get('status', '')
    if status_filter:
        qs = qs.filter(status=status_filter)

    return render(request, 'approvals/officer_queue.html', {
        'subapps': qs,
        'status_filter': status_filter,
        'department': profile.department if profile else None,
    })


@require_roles('officer', 'admin')
def officer_review(request, pk):
    role = get_user_role(request.user)
    profile = getattr(request.user, 'profile', None)
    if role == 'officer' and profile and profile.department:
        subapp = get_object_or_404(DepartmentSubApplication, pk=pk, department=profile.department)
    else:
        subapp = get_object_or_404(DepartmentSubApplication, pk=pk)

    if request.method == 'POST':
        form = OfficerReviewForm(request.POST, instance=subapp)
        if form.is_valid():
            with transaction.atomic():
                obj = form.save(commit=False)
                obj.reviewed_by = request.user
                if obj.status == 'approved' and not obj.approved_at:
                    obj.approved_at = timezone.now()
                obj.save()

                # Update master CAF status
                caf = obj.caf
                statuses = list(caf.sub_applications.values_list('status', flat=True))
                if statuses and all(s == 'approved' for s in statuses):
                    caf.status = 'completed'
                elif any(s in ('under_review', 'query_raised', 'approved', 'rejected') for s in statuses):
                    caf.status = 'in_review'
                caf.save(update_fields=['status'])

                # Auto-create compliance task on approval (Process 3.0 -> Process 4.0)
                if obj.status == 'approved' and not obj.compliance_tasks.exists():
                    freq_days = obj.license_type.compliance_frequency_days
                    freq_label = 'monthly' if freq_days <= 45 else ('quarterly' if freq_days <= 120 else 'annual')
                    ComplianceTask.objects.create(
                        enterprise=caf.enterprise,
                        sub_application=obj,
                        title=f"{obj.license_type.name} — Renewal / Return",
                        authority=obj.department.name,
                        frequency=freq_label,
                        due_date=timezone.localdate() + timedelta(days=freq_days),
                        notes=f"Auto-scheduled upon approval of {obj.sub_tracking_id}.",
                    )

            messages.success(request, f'Review updated for {subapp.sub_tracking_id} ({obj.get_status_display()}).')
            return redirect('approvals:officer_queue')
    else:
        form = OfficerReviewForm(instance=subapp)

    docs = subapp.caf.supporting_documents.all()
    return render(request, 'approvals/officer_review.html', {
        'form': form,
        'subapp': subapp,
        'docs': docs,
    })


@require_roles('admin')
def license_rule_list(request):
    rules = LicenseType.objects.select_related('department').all()
    return render(request, 'approvals/rule_list.html', {'rules': rules})


@require_roles('admin')
def license_rule_create(request):
    if request.method == 'POST':
        form = LicenseRuleForm(request.POST)
        if form.is_valid():
            rule = form.save()
            messages.success(request, f'License rule "{rule.name}" added.')
            return redirect('approvals:rule_list')
    else:
        form = LicenseRuleForm()
    return render(request, 'approvals/rule_form.html', {'form': form, 'mode': 'Add'})


@require_roles('admin')
def license_rule_edit(request, pk):
    rule = get_object_or_404(LicenseType, pk=pk)
    if request.method == 'POST':
        form = LicenseRuleForm(request.POST, instance=rule)
        if form.is_valid():
            form.save()
            messages.success(request, f'License rule "{rule.name}" updated.')
            return redirect('approvals:rule_list')
    else:
        form = LicenseRuleForm(instance=rule)
    return render(request, 'approvals/rule_form.html', {'form': form, 'mode': 'Edit'})


@require_roles('admin')
def license_rule_delete(request, pk):
    rule = get_object_or_404(LicenseType, pk=pk)
    if request.method == 'POST':
        name = rule.name
        rule.delete()
        messages.success(request, f'License rule "{name}" deleted.')
        return redirect('approvals:rule_list')
    return render(request, 'confirm_delete.html', {
        'object_name': rule.name,
        'object_type': 'License Rule',
        'cancel_url': 'approvals:rule_list',
    })
