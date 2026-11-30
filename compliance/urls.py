from django.urls import path
from . import views

app_name = 'compliance'

urlpatterns = [
    path('', views.compliance_list, name='list'),
    path('create/', views.compliance_create, name='create'),
    path('<int:pk>/edit/', views.compliance_edit, name='edit'),
    path('<int:pk>/complete/', views.compliance_complete, name='complete'),
    path('<int:pk>/delete/', views.compliance_delete, name='delete'),
]

