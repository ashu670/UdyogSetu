from django.urls import path
from . import views

app_name = 'schemes'

urlpatterns = [
    path('', views.scheme_finder, name='finder'),
    path('create/', views.scheme_create, name='create'),
    path('<int:pk>/edit/', views.scheme_edit, name='edit'),
    path('<int:pk>/delete/', views.scheme_delete, name='delete'),
    path('apply/', views.scheme_apply, name='apply'),
    path('applications/', views.scheme_app_list, name='app_list'),
    path('applications/<int:pk>/edit/', views.scheme_app_edit, name='app_edit'),
    path('applications/<int:pk>/delete/', views.scheme_app_delete, name='app_delete'),
    path('applications/<int:pk>/review/', views.scheme_app_review, name='app_review'),
]

