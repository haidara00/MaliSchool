from django.urls import path
from . import views

urlpatterns = [
    path('', views.reports_dashboard, name='reports_dashboard'),
    path('bulletin/<int:student_id>/trimestre/<int:trimester>/', views.generate_report_card, name='report_card_trimester'),
    path('bulletin/<int:student_id>/annuel/', views.generate_report_card, name='report_card_annual'),
]