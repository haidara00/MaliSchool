from django.urls import path
from . import views

urlpatterns = [
    path('', views.grade_entry, name='grade_entry'),
    path('ranking/<int:class_id>/', views.class_ranking, name='class_ranking'),
]