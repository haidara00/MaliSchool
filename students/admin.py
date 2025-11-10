from django.contrib import admin
from .models import Student, StudentClassAssignment

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['student_id', 'last_name', 'first_name', 'date_of_birth', 'gender']
    search_fields = ['student_id', 'last_name', 'first_name']
    list_filter = ['gender']

@admin.register(StudentClassAssignment)
class StudentClassAssignmentAdmin(admin.ModelAdmin):
    list_display = ['student', 'class_section', 'academic_year', 'roll_number', 'status']
    list_filter = ['academic_year', 'class_section', 'status']
    search_fields = ['student__last_name', 'student__first_name']