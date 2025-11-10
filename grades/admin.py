from django.contrib import admin
from .models import Grade

@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'academic_year', 'note_devoir', 'note_examen', 'final_grade', 'get_mention']
    list_filter = ['academic_year', 'subject__class_level', 'subject']
    search_fields = ['student__last_name', 'student__first_name']
    
    def get_mention(self, obj):
        return obj.get_mention()
    get_mention.short_description = "Mention"