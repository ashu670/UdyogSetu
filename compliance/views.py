from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import EnterpriseProfile
from udyogsetu.mixins import get_user_role
from .forms import ComplianceTaskForm
from .models import ComplianceTask


@login_required
def compliance_list(request):
    role = get_user_role(request.user)
    if role == 'admin':
        tasks = ComplianceTask.objects.select_related('enterprise').all()
    else:
        tasks = ComplianceTask.objects.filter(enterprise__owner=request.user).select_related('enterprise')

    for t in tasks:
        if t.status != 'completed':
            synced = t.sync_status()
            if synced != t.status:
                t.status = synced
                t.save(update_fields=['status'])

    total = tasks.count()
    completed = tasks.filter(status='completed').count()
    health_score = round((completed / total) * 100) if total else 100

    status_filter = request.GET.get('status', '')
    if status_filter:
        tasks = tasks.filter(status=status_filter)

    return render(request, 'compliance/task_list.html', {
        'tasks': tasks,
        'status_filter': status_filter,
        'health_score': health_score,
        'total_count': total,
        'completed_count': completed,
    })


@login_required
def compliance_create(request):
    if not EnterpriseProfile.objects.filter(owner=request.user).exists() and not request.user.is_superuser:
        messages.info(request, 'Create an Enterprise Profile first to add compliance tasks.')
        return redirect('accounts:enterprise_create')

    if request.method == 'POST':
        form = ComplianceTaskForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            if task.status == 'completed' and not task.completed_at:
                task.completed_at = timezone.now()
            task.save()
            messages.success(request, f'Compliance task "{task.title}" created.')
            return redirect('compliance:list')
    else:
        form = ComplianceTaskForm(user=request.user)
    return render(request, 'compliance/task_form.html', {'form': form, 'mode': 'Add'})


@login_required
def compliance_edit(request, pk):
    role = get_user_role(request.user)
    if role == 'admin':
        task = get_object_or_404(ComplianceTask, pk=pk)
    else:
        task = get_object_or_404(ComplianceTask, pk=pk, enterprise__owner=request.user)

    if request.method == 'POST':
        form = ComplianceTaskForm(request.POST, request.FILES, instance=task, user=request.user)
        if form.is_valid():
            obj = form.save(commit=False)
            if obj.status == 'completed' and not obj.completed_at:
                obj.completed_at = timezone.now()
            elif obj.status != 'completed':
                obj.completed_at = None
            obj.save()
            messages.success(request, f'Compliance task "{obj.title}" updated.')
            return redirect('compliance:list')
    else:
        form = ComplianceTaskForm(instance=task, user=request.user)
    return render(request, 'compliance/task_form.html', {'form': form, 'mode': 'Edit', 'task': task})


@login_required
def compliance_complete(request, pk):
    role = get_user_role(request.user)
    if role == 'admin':
        task = get_object_or_404(ComplianceTask, pk=pk)
    else:
        task = get_object_or_404(ComplianceTask, pk=pk, enterprise__owner=request.user)
    if request.method == 'POST':
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save(update_fields=['status', 'completed_at'])
        messages.success(request, f'Marked "{task.title}" as completed.')
    return redirect('compliance:list')


@login_required
def compliance_delete(request, pk):
    role = get_user_role(request.user)
    if role == 'admin':
        task = get_object_or_404(ComplianceTask, pk=pk)
    else:
        task = get_object_or_404(ComplianceTask, pk=pk, enterprise__owner=request.user)
    if request.method == 'POST':
        title = task.title
        task.delete()
        messages.success(request, f'Compliance task "{title}" deleted.')
        return redirect('compliance:list')
    return render(request, 'confirm_delete.html', {
        'object_name': task.title,
        'object_type': 'Compliance Task',
        'cancel_url': 'compliance:list',
    })
