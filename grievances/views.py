from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from approvals.models import CommonApplication
from udyogsetu.mixins import get_user_role, require_roles
from .forms import DocumentItemForm, FeePaymentForm, GrievanceResolutionForm, GrievanceTicketForm
from .models import DocumentItem, FeeReceipt, GrievanceTicket


@login_required
def doc_list(request):
    docs = DocumentItem.objects.filter(owner=request.user).select_related('enterprise')
    return render(request, 'grievances/doc_list.html', {'documents': docs})


@login_required
def doc_create(request):
    if request.method == 'POST':
        form = DocumentItemForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.owner = request.user
            doc.save()
            messages.success(request, f'Document "{doc.title}" uploaded to vault.')
            return redirect('grievances:doc_list')
    else:
        form = DocumentItemForm(user=request.user)
    return render(request, 'grievances/doc_form.html', {'form': form, 'mode': 'Upload'})


@login_required
def doc_edit(request, pk):
    doc = get_object_or_404(DocumentItem, pk=pk, owner=request.user)
    if request.method == 'POST':
        form = DocumentItemForm(request.POST, request.FILES, instance=doc, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, f'Document "{doc.title}" updated.')
            return redirect('grievances:doc_list')
    else:
        form = DocumentItemForm(instance=doc, user=request.user)
    return render(request, 'grievances/doc_form.html', {'form': form, 'mode': 'Edit', 'doc': doc})


@login_required
def doc_delete(request, pk):
    doc = get_object_or_404(DocumentItem, pk=pk, owner=request.user)
    if request.method == 'POST':
        title = doc.title
        doc.file.delete(save=False)
        doc.delete()
        messages.success(request, f'Document "{title}" deleted.')
        return redirect('grievances:doc_list')
    return render(request, 'confirm_delete.html', {
        'object_name': doc.title,
        'object_type': 'Uploaded Document',
        'cancel_url': 'grievances:doc_list',
    })


@login_required
def caf_pay(request, caf_pk):
    caf = get_object_or_404(CommonApplication, pk=caf_pk, applicant=request.user)
    if caf.is_paid and hasattr(caf, 'receipt'):
        return redirect('grievances:receipt_detail', pk=caf.receipt.pk)

    if request.method == 'POST':
        form = FeePaymentForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                receipt = form.save(commit=False)
                receipt.caf = caf
                receipt.paid_by = request.user
                receipt.amount = caf.total_fee
                receipt.save()
                caf.is_paid = True
                if caf.status == 'draft':
                    caf.status = 'submitted'
                caf.save(update_fields=['is_paid', 'status'])
            messages.success(request, f'Fee payment recorded! Receipt {receipt.receipt_number} generated.')
            return redirect('grievances:receipt_detail', pk=receipt.pk)
    else:
        form = FeePaymentForm()

    return render(request, 'grievances/fee_checkout.html', {'form': form, 'caf': caf})


@login_required
def receipt_detail(request, pk):
    role = get_user_role(request.user)
    if role in ('admin', 'officer'):
        receipt = get_object_or_404(FeeReceipt.objects.select_related('caf', 'caf__enterprise'), pk=pk)
    else:
        receipt = get_object_or_404(FeeReceipt.objects.select_related('caf', 'caf__enterprise'), pk=pk, paid_by=request.user)
    return render(request, 'grievances/receipt_detail.html', {'receipt': receipt})


@login_required
def grievance_list(request):
    role = get_user_role(request.user)
    if role in ('admin', 'officer'):
        tickets = GrievanceTicket.objects.select_related('submitted_by', 'caf').all()
    else:
        tickets = GrievanceTicket.objects.filter(submitted_by=request.user).select_related('caf')
    return render(request, 'grievances/ticket_list.html', {'tickets': tickets})


@login_required
def grievance_create(request):
    if request.method == 'POST':
        form = GrievanceTicketForm(request.POST, user=request.user)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.submitted_by = request.user
            ticket.save()
            messages.success(request, f'Grievance ticket {ticket.ticket_id} submitted.')
            return redirect('grievances:ticket_list')
    else:
        form = GrievanceTicketForm(user=request.user)
    return render(request, 'grievances/ticket_form.html', {'form': form, 'mode': 'Raise'})


@login_required
def grievance_edit(request, pk):
    ticket = get_object_or_404(GrievanceTicket, pk=pk, submitted_by=request.user)
    if ticket.status == 'resolved':
        messages.warning(request, 'Resolved tickets cannot be edited.')
        return redirect('grievances:ticket_list')
    if request.method == 'POST':
        form = GrievanceTicketForm(request.POST, instance=ticket, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, f'Ticket {ticket.ticket_id} updated.')
            return redirect('grievances:ticket_list')
    else:
        form = GrievanceTicketForm(instance=ticket, user=request.user)
    return render(request, 'grievances/ticket_form.html', {'form': form, 'mode': 'Edit', 'ticket': ticket})


@login_required
def grievance_delete(request, pk):
    role = get_user_role(request.user)
    if role == 'admin':
        ticket = get_object_or_404(GrievanceTicket, pk=pk)
    else:
        ticket = get_object_or_404(GrievanceTicket, pk=pk, submitted_by=request.user)
    if request.method == 'POST':
        tid = ticket.ticket_id
        ticket.delete()
        messages.success(request, f'Ticket {tid} deleted.')
        return redirect('grievances:ticket_list')
    return render(request, 'confirm_delete.html', {
        'object_name': f"{ticket.ticket_id} ({ticket.subject})",
        'object_type': 'Grievance Ticket',
        'cancel_url': 'grievances:ticket_list',
    })


@require_roles('officer', 'admin')
def grievance_resolve(request, pk):
    ticket = get_object_or_404(GrievanceTicket, pk=pk)
    if request.method == 'POST':
        form = GrievanceResolutionForm(request.POST, instance=ticket)
        if form.is_valid():
            form.save()
            messages.success(request, f'Ticket {ticket.ticket_id} updated to {ticket.get_status_display()}.')
            return redirect('grievances:ticket_list')
    else:
        form = GrievanceResolutionForm(instance=ticket)
    return render(request, 'grievances/ticket_resolve.html', {'form': form, 'ticket': ticket})
