from django.urls import path
from . import views

app_name = 'approvals'

urlpatterns = [
    path('wizard/', views.license_wizard, name='wizard'),
    path('caf/', views.caf_list, name='caf_list'),
    path('caf/create/', views.caf_create, name='caf_create'),
    path('caf/<int:pk>/', views.caf_detail, name='caf_detail'),
    path('caf/<int:pk>/edit/', views.caf_edit, name='caf_edit'),
    path('caf/<int:pk>/delete/', views.caf_delete, name='caf_delete'),
    path('subapp/<int:pk>/reply/', views.subapp_reply, name='subapp_reply'),
    path('subapp/<int:pk>/certificate/', views.noc_certificate, name='noc_certificate'),
    path('officer/queue/', views.officer_queue, name='officer_queue'),
    path('officer/review/<int:pk>/', views.officer_review, name='officer_review'),
    path('rules/', views.license_rule_list, name='rule_list'),
    path('rules/create/', views.license_rule_create, name='rule_create'),
    path('rules/<int:pk>/edit/', views.license_rule_edit, name='rule_edit'),
    path('rules/<int:pk>/delete/', views.license_rule_delete, name='rule_delete'),
]

