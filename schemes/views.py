from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import EnterpriseProfile
from udyogsetu.mixins import get_user_role, require_roles
from .forms import GovernmentSchemeForm, SchemeApplicationForm, SchemeReviewForm
from .models import GovernmentScheme, SchemeApplication


def scheme_finder(request):
    schemes = GovernmentScheme.objects.filter(is_active=True)
    if request.user.is_authenticated and get_user_role(request.user) == 'admin':
        schemes = GovernmentScheme.objects.all()

    q = request.GET.get('q', '').strip()
    level = request.GET.get('level', '').strip()
    ent_id = request.GET.get('enterprise', '').strip()

    if q:
        schemes = schemes.filter(
            Q(name__icontains=q) | Q(ministry__icontains=q) | Q(benefit_summary__icontains=q)
        )
    if level:
        schemes = schemes.filter(level=level)

    enterprises = EnterpriseProfile.objects.none()
    selected_enterprise = None
    if request.user.is_authenticated:
        enterprises = EnterpriseProfile.objects.filter(owner=request.user)
        if ent_id.isdigit():
            selected_enterprise = enterprises.filter(pk=int(ent_id)).first()
        elif enterprises.exists():
            selected_enterprise = enterprises.first()

    scheme_rows = []
    for s in schemes:
        eligible = s.is_eligible_for(selected_enterprise) if selected_enterprise else None
        scheme_rows.append({'scheme': s, 'eligible': eligible})

    return render(request, 'schemes/scheme_finder.html', {
        'scheme_rows': scheme_rows,
        'enterprises': enterprises,
        'selected_enterprise': selected_enterprise,
        'q': q,
        'level': level,
    })


@require_roles('admin')
def scheme_create(request):
    if request.method == 'POST':
        form = GovernmentSchemeForm(request.POST)
        if form.is_valid():
            s = form.save()
            messages.success(request, f'Scheme "{s.name}" created.')
            return redirect('schemes:finder')
    else:
        form = GovernmentSchemeForm()
    return render(request, 'schemes/scheme_form.html', {'form': form, 'mode': 'Add'})


@require_roles('admin')
def scheme_edit(request, pk):
    s = get_object_or_404(GovernmentScheme, pk=pk)
    if request.method == 'POST':
        form = GovernmentSchemeForm(request.POST, instance=s)
        if form.is_valid():
            form.save()
            messages.success(request, f'Scheme "{s.name}" updated.')
            return redirect('schemes:finder')
    else:
        form = GovernmentSchemeForm(instance=s)
    return render(request, 'schemes/scheme_form.html', {'form': form, 'mode': 'Edit'})


@require_roles('admin')
def scheme_delete(request, pk):
    s = get_object_or_404(GovernmentScheme, pk=pk)
    if request.method == 'POST':
        name = s.name
        s.delete()
        messages.success(request, f'Scheme "{name}" deleted.')
        return redirect('schemes:finder')
    return render(request, 'confirm_delete.html', {
        'object_name': s.name,
        'object_type': 'Government Scheme',
        'cancel_url': 'schemes:finder',
    })


@login_required
def scheme_apply(request):
    if not EnterpriseProfile.objects.filter(owner=request.user).exists():
        messages.info(request, 'Create an Enterprise Profile first before applying for a subsidy scheme.')
        return redirect('accounts:enterprise_create')

    if request.method == 'POST':
        form = SchemeApplicationForm(request.POST, user=request.user)
        if form.is_valid():
            app = form.save(commit=False)
            app.applicant = request.user
            app.save()
            messages.success(request, f'Scheme application {app.reference_id} submitted!')
            return redirect('schemes:app_list')
    else:
        initial = {}
        scheme_id = request.GET.get('scheme')
        if scheme_id and scheme_id.isdigit():
            initial['scheme'] = int(scheme_id)
        first_ent = EnterpriseProfile.objects.filter(owner=request.user).first()
        if first_ent:
            initial['enterprise'] = first_ent.pk
        form = SchemeApplicationForm(initial=initial, user=request.user)
    return render(request, 'schemes/scheme_apply.html', {'form': form, 'mode': 'Submit'})


@login_required
def scheme_app_list(request):
    role = get_user_role(request.user)
    if role in ('admin', 'officer'):
        apps = SchemeApplication.objects.select_related('scheme', 'enterprise', 'applicant').all()
    else:
        apps = SchemeApplication.objects.filter(applicant=request.user).select_related('scheme', 'enterprise')
    return render(request, 'schemes/scheme_app_list.html', {'applications': apps})


@login_required
def scheme_app_edit(request, pk):
    app = get_object_or_404(SchemeApplication, pk=pk, applicant=request.user)
    if app.status != 'applied':
        messages.warning(request, 'Only applications in Applied status can be edited.')
        return redirect('schemes:app_list')
    if request.method == 'POST':
        form = SchemeApplicationForm(request.POST, instance=app, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, f'Application {app.reference_id} updated.')
            return redirect('schemes:app_list')
    else:
        form = SchemeApplicationForm(instance=app, user=request.user)
    return render(request, 'schemes/scheme_apply.html', {'form': form, 'mode': 'Edit', 'application': app})


@login_required
def scheme_app_delete(request, pk):
    app = get_object_or_404(SchemeApplication, pk=pk, applicant=request.user)
    if app.status == 'sanctioned':
        messages.error(request, 'Sanctioned applications cannot be withdrawn.')
        return redirect('schemes:app_list')
    if request.method == 'POST':
        ref = app.reference_id
        app.delete()
        messages.success(request, f'Scheme application {ref} withdrawn.')
        return redirect('schemes:app_list')
    return render(request, 'confirm_delete.html', {
        'object_name': f"{app.reference_id} ({app.scheme.name})",
        'object_type': 'Scheme Application',
        'cancel_url': 'schemes:app_list',
    })


@require_roles('officer', 'admin')
def scheme_app_review(request, pk):
    app = get_object_or_404(SchemeApplication, pk=pk)
    if request.method == 'POST':
        form = SchemeReviewForm(request.POST, instance=app)
        if form.is_valid():
            form.save()
            messages.success(request, f'Status updated for {app.reference_id}.')
            return redirect('schemes:app_list')
    else:
        form = SchemeReviewForm(instance=app)
    return render(request, 'schemes/scheme_review.html', {'form': form, 'application': app})
