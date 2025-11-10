from django.shortcuts import render
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from school.models import AcademicYear, ClassSection, SchoolInformation
from students.models import Student, StudentClassAssignment
from grades.models import Grade
from decimal import Decimal
import io
from datetime import datetime

from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse
from django.template.loader import render_to_string
from weasyprint import HTML
from weasyprint.text.fonts import FontConfiguration
from school.models import AcademicYear, ClassSection, SchoolInformation
from students.models import Student, StudentClassAssignment
from grades.models import Grade
from decimal import Decimal
import io
from datetime import datetime
from django.contrib.auth.decorators import login_required

@login_required
def generate_report_card(request, student_id, trimester=None):
    student = get_object_or_404(Student, id=student_id)
    current_year = AcademicYear.objects.filter(is_current=True).first()
    school_info = SchoolInformation.objects.filter(is_active=True).first()
    
    assignment = student.studentclassassignment_set.filter(
        academic_year=current_year, status='active'
    ).first()
    
    if not assignment:
        return HttpResponse("Élève non assigné à une classe")
    
    # Get grades - ENSURING ONE PER SUBJECT
    grades = Grade.objects.filter(
        student=student,
        academic_year=current_year,
        trimester=trimester
    ).select_related('subject').order_by('subject__name')
    
    # Check for duplicate subjects
    seen_subjects = set()
    duplicate_subjects = []
    for grade in grades:
        if grade.subject.name in seen_subjects:
            duplicate_subjects.append(grade.subject.name)
        seen_subjects.add(grade.subject.name)
    
    if duplicate_subjects:
        print(f"⚠️ DUPLICATE SUBJECTS FOUND: {duplicate_subjects}")
        # Remove duplicates - keep only the first occurrence
        grades = list(grades)
        unique_grades = []
        seen = set()
        for grade in grades:
            if grade.subject.name not in seen:
                unique_grades.append(grade)
                seen.add(grade.subject.name)
        grades = unique_grades
    
    report_type = f"TRIMESTRE {trimester}"
    
    # Prepare table data
    table_data = []
    total_weighted = Decimal('0')
    total_coefficients = Decimal('0')
    weighted_calculation = []
    
    for grade in grades:
        coefficient = grade.subject.coefficient
        final_grade = grade.final_grade
        weighted = grade.weighted_grade or Decimal('0')
        
        if final_grade:
            total_weighted += weighted
            total_coefficients += Decimal(str(coefficient))
            weighted_calculation.append(f"{weighted:.2f}")
        
        table_data.append({
            'matiere': grade.subject.name,
            'devoir': f"{grade.note_devoir:.2f}" if grade.note_devoir else '-',
            'composition': f"{grade.note_examen:.2f}" if grade.note_examen else '-',
            'coefficient': coefficient,
            'note_ponderee': f"{weighted:.2f}" if weighted else '-',
            'mention': grade.get_mention() or '-',
            'is_average': False
        })
    
    # Calculate moyenne générale
    moyenne_generale = (total_weighted / total_coefficients) if total_coefficients > 0 else None
    mention_generale = "Non noté"
    if moyenne_generale:
        if moyenne_generale >= Decimal('16.0'): mention_generale = "Très Bien"
        elif moyenne_generale >= Decimal('14.0'): mention_generale = "Bien"
        elif moyenne_generale >= Decimal('12.0'): mention_generale = "Assez Bien"
        elif moyenne_generale >= Decimal('9.5'): mention_generale = "Passable"
        else: mention_generale = "Échec"
    
    # Add moyenne générale row
    table_data.append({
        'matiere': 'MOYENNE GÉNÉRALE',
        'devoir': '',
        'composition': '',
        'coefficient': total_coefficients,
        'note_ponderee': f"{total_weighted:.2f}" if total_weighted else '-',
        'mention': mention_generale,
        'is_average': True
    })
    
    # Render HTML template
    html_string = render_to_string('reports/report_card.html', {
        'student': student,
        'current_year': current_year,
        'school_info': school_info,
        'assignment': assignment,
        'report_type': report_type,
        'table_data': table_data,
        'weighted_sum': ' + '.join(weighted_calculation) if weighted_calculation else '0',
        'total_coefficients': total_coefficients,
        'moyenne_generale': f"{moyenne_generale:.2f}" if moyenne_generale else '-',
        'mention_generale': mention_generale,
    })
    
    # Generate PDF
    font_config = FontConfiguration()
    html = HTML(string=html_string)
    pdf_file = html.write_pdf(font_config=font_config)
    
    # Prepare response
    response = HttpResponse(pdf_file, content_type='application/pdf')
    filename = f"bulletin_{student.last_name}_{student.first_name}_{report_type.replace(' ', '_')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response

@login_required
def reports_dashboard(request):
    current_year = AcademicYear.objects.filter(is_current=True).first()
    classes = ClassSection.objects.filter(academic_year=current_year)
    
    context = {
        'current_year': current_year,
        'classes': classes,
    }
    return render(request, 'reports/reports_dashboard.html', context)

@login_required
def reports_dashboard(request):
    return render(request, 'reports/reports_dashboard.html')