from school.models import AcademicYear

def current_year(request):
    current_year = AcademicYear.objects.filter(is_current=True).first()
    return {
        'current_year': current_year
    }