from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import EnterpriseProfileForm, RegisterForm, UserProfileForm
from .models import EnterpriseProfile, UserProfile


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to UdyogSetu, {user.first_name or user.username}!')
            return redirect('dashboard')
    else:
        form = RegisterForm()
    return render(request, 'accounts/register.html', {'form': form})


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account profile updated.')
            return redirect('accounts:profile')
    else:
        form = UserProfileForm(instance=profile)
    return render(request, 'accounts/profile.html', {'form': form, 'profile': profile})


@login_required
def enterprise_list(request):
    if request.user.is_superuser or getattr(getattr(request.user, 'profile', None), 'role', '') == 'admin':
        enterprises = EnterpriseProfile.objects.select_related('owner').all()
    else:
        enterprises = EnterpriseProfile.objects.filter(owner=request.user)
    return render(request, 'accounts/enterprise_list.html', {'enterprises': enterprises})


@login_required
def enterprise_create(request):
    if request.method == 'POST':
        form = EnterpriseProfileForm(request.POST)
        if form.is_valid():
            ent = form.save(commit=False)
            ent.owner = request.user
            ent.save()
            messages.success(request, f'Enterprise "{ent.enterprise_name}" created successfully.')
            return redirect('accounts:enterprise_list')
    else:
        form = EnterpriseProfileForm()
    return render(request, 'accounts/enterprise_form.html', {'form': form, 'mode': 'Create'})


@login_required
def enterprise_detail(request, pk):
    if request.user.is_superuser or getattr(getattr(request.user, 'profile', None), 'role', '') == 'admin':
        ent = get_object_or_404(EnterpriseProfile, pk=pk)
    else:
        ent = get_object_or_404(EnterpriseProfile, pk=pk, owner=request.user)
    return render(request, 'accounts/enterprise_detail.html', {'enterprise': ent})


@login_required
def enterprise_edit(request, pk):
    ent = get_object_or_404(EnterpriseProfile, pk=pk, owner=request.user)
    if request.method == 'POST':
        form = EnterpriseProfileForm(request.POST, instance=ent)
        if form.is_valid():
            form.save()
            messages.success(request, f'Enterprise "{ent.enterprise_name}" updated.')
            return redirect('accounts:enterprise_detail', pk=ent.pk)
    else:
        form = EnterpriseProfileForm(instance=ent)
    return render(request, 'accounts/enterprise_form.html', {'form': form, 'mode': 'Edit', 'enterprise': ent})


@login_required
def enterprise_delete(request, pk):
    ent = get_object_or_404(EnterpriseProfile, pk=pk, owner=request.user)
    if request.method == 'POST':
        name = ent.enterprise_name
        ent.delete()
        messages.success(request, f'Enterprise "{name}" deleted.')
        return redirect('accounts:enterprise_list')
    return render(request, 'confirm_delete.html', {
        'object_name': ent.enterprise_name,
        'object_type': 'Enterprise KYB Profile',
        'cancel_url': 'accounts:enterprise_list',
    })
