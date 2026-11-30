from django.urls import path
from . import views

app_name = 'grievances'

urlpatterns = [
    path('documents/', views.doc_list, name='doc_list'),
    path('documents/upload/', views.doc_create, name='doc_create'),
    path('documents/<int:pk>/edit/', views.doc_edit, name='doc_edit'),
    path('documents/<int:pk>/delete/', views.doc_delete, name='doc_delete'),
    path('pay/<int:caf_pk>/', views.caf_pay, name='caf_pay'),
    path('receipt/<int:pk>/', views.receipt_detail, name='receipt_detail'),
    path('grievances/', views.grievance_list, name='ticket_list'),
    path('grievances/create/', views.grievance_create, name='ticket_create'),
    path('grievances/<int:pk>/edit/', views.grievance_edit, name='ticket_edit'),
    path('grievances/<int:pk>/delete/', views.grievance_delete, name='ticket_delete'),
    path('grievances/<int:pk>/resolve/', views.grievance_resolve, name='ticket_resolve'),
]

