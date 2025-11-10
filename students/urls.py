from django.urls import path
from . import views

urlpatterns = [
    path('', views.students_list, name='students_list'),
    path('class/<int:class_id>/', views.students_list, name='students_list_class'),
    path('<int:student_id>/', views.student_detail, name='student_detail'),
    path('add/', views.add_student, name='add_student'),
    path('<int:student_id>/edit/', views.edit_student, name='edit_student'),
    path('<int:student_id>/delete/', views.delete_student, name='delete_student'),
    path('bulk-assign/', views.bulk_assign_class, name='bulk_assign_class'),

]