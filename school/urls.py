from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('accounts/login/', auth_views.LoginView.as_view(), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),    path('classes/', views.classes_list, name='classes_list'),
    path('classes/<int:class_id>/', views.class_detail, name='class_detail'),
    path('classes/management/', views.class_management, name='class_management'),
    path('classes/add/', views.add_class, name='add_class'),
    path('classes/<int:class_id>/edit/', views.edit_class, name='edit_class'),
    path('subjects/add/', views.add_subject, name='add_subject'),
    path('subjects/<int:subject_id>/edit/', views.edit_subject, name='edit_subject'),
]