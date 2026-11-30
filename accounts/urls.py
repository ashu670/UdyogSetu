from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='accounts/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('register/', views.register, name='register'),
    path('profile/', views.profile_view, name='profile'),
    path('enterprises/', views.enterprise_list, name='enterprise_list'),
    path('enterprises/create/', views.enterprise_create, name='enterprise_create'),
    path('enterprises/<int:pk>/', views.enterprise_detail, name='enterprise_detail'),
    path('enterprises/<int:pk>/edit/', views.enterprise_edit, name='enterprise_edit'),
    path('enterprises/<int:pk>/delete/', views.enterprise_delete, name='enterprise_delete'),
]

