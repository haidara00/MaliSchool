from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q
from school.models import AcademicYear, ClassSection, Subject
from students.models import Student, StudentClassAssignment
from .models import Grade
from decimal import Decimal
import json
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.contrib.auth.decorators import login_required

@login_required
def grade_entry(request):
    current_year = AcademicYear.objects.filter(is_current=True).first()
    classes = ClassSection.objects.filter(academic_year=current_year)
    
    selected_class = None
    subjects = []
    students = []
    current_student_index = 0
    
    class_id = request.GET.get('class_id')
    subject_id = request.GET.get('subject_id') 
    trimester = request.GET.get('trimester', 1)
    student_index = request.GET.get('student_index', 0)
    
    if class_id:
        selected_class = get_object_or_404(ClassSection, id=class_id)
        assignments = StudentClassAssignment.objects.filter(
            class_section=selected_class,
            status='active'
        ).select_related('student').order_by('student__last_name', 'student__first_name')
        students = [assignment.student for assignment in assignments]
        subjects = Subject.objects.filter(class_level=selected_class.class_level)
    
    if subject_id:
        selected_subject = get_object_or_404(Subject, id=subject_id)
    
    # Get current student
    # Get current student - FIXED VERSION
    current_student = None
    current_student_index = 0

    if students:
        try:
            # Convert to int safely
            student_index_int = int(student_index) if student_index else 0
            # Ensure index is within bounds
            if 0 <= student_index_int < len(students):
                current_student_index = student_index_int
                current_student = students[current_student_index]
            else:
                current_student_index = 0
                current_student = students[0] if students else None
        except (ValueError, TypeError):
            # Default to first student if conversion fails
            current_student_index = 0
            current_student = students[0] if students else None
    # Handle grade submission for current student
    # Handle grade submission for current student
    if request.method == 'POST' and current_student and subject_id:
        action = request.POST.get('action')
        subject = get_object_or_404(Subject, id=subject_id)
        
        try:
            if action == 'save':
                # SAVE GRADE
                note_devoir = request.POST.get('note_devoir')
                note_examen = request.POST.get('note_examen')
                
                # Check if grade exists
                existing_grade = Grade.objects.filter(
                    student=current_student,
                    subject=subject,
                    academic_year=current_year,
                    trimester=trimester
                ).first()
                
                if existing_grade:
                    # Update existing grade
                    existing_grade.note_devoir = note_devoir if note_devoir else None
                    existing_grade.note_examen = note_examen if note_examen else None
                    existing_grade.full_clean()
                    existing_grade.save()
                    messages.success(request, f"✅ Note modifiée pour {current_student.first_name}!")
                else:
                    # Create new grade
                    grade = Grade(
                        student=current_student,
                        subject=subject,
                        academic_year=current_year,
                        trimester=trimester,
                        note_devoir=note_devoir if note_devoir else None,
                        note_examen=note_examen if note_examen else None
                    )
                    grade.full_clean()
                    grade.save()
                    messages.success(request, f"✅ Note enregistrée pour {current_student.first_name}!")
                    
            elif action == 'skip':
                # SKIP STUDENT - Mark as absent
                existing_grade = Grade.objects.filter(
                    student=current_student,
                    subject=subject,
                    academic_year=current_year,
                    trimester=trimester
                ).first()
                
                if existing_grade:
                    # Update existing grade to null (student was absent)
                    existing_grade.note_devoir = None
                    existing_grade.note_examen = None
                    existing_grade.save()
                    messages.info(request, f"⏭️ {current_student.first_name} marqué comme absent")
                else:
                    # Create grade with null values (explicit absence)
                    grade = Grade(
                        student=current_student,
                        subject=subject,
                        academic_year=current_year,
                        trimester=trimester,
                        note_devoir=None,
                        note_examen=None
                    )
                    grade.save()
                    messages.info(request, f"⏭️ {current_student.first_name} marqué comme absent")
            
            # Move to next student after both save and skip
            next_index = current_student_index + 1
            if next_index < len(students):
                return redirect(f"{request.path}?class_id={class_id}&subject_id={subject_id}&trimester={trimester}&student_index={next_index}")
            else:
                messages.success(request, "🎉 Tous les élèves ont été traités!")
                return redirect(f"{request.path}?class_id={class_id}&subject_id={subject_id}&trimester={trimester}")
                
        except ValidationError as e:
            messages.error(request, f"❌ Erreur de validation: {e}")
        except Exception as e:
            messages.error(request, f"❌ Erreur technique: {str(e)}")
    # Get existing grade for current student
    existing_grade = None
    if current_student and subject_id:
        existing_grade = Grade.objects.filter(
            student=current_student,
            subject_id=subject_id,
            academic_year=current_year,
            trimester=trimester
        ).first()
    
    context = {
        'current_year': current_year,
        'classes': classes,
        'selected_class': selected_class,
        'subjects': subjects,
        'students': students,
        'current_student': current_student,
        'current_student_index': current_student_index,
        'total_students': len(students),
        'trimester': int(trimester),
        'selected_subject_id': subject_id,
        'existing_grade': existing_grade,
    }
    return render(request, 'grades/grade_entry.html', context)
@login_required
def class_ranking(request, class_id):
    current_year = AcademicYear.objects.filter(is_current=True).first()
    class_section = get_object_or_404(ClassSection, id=class_id)
    trimester = int(request.GET.get('trimester', 1))
    
    # Get all students in this class
    assignments = StudentClassAssignment.objects.filter(
        class_section=class_section,
        status='active'
    ).select_related('student')
    
    student_rankings = []
    
    for assignment in assignments:
        student = assignment.student
        
        # Get all grades for this student in the selected trimester
        grades = Grade.objects.filter(
            student=student,
            academic_year=current_year,
            trimester=trimester
        ).select_related('subject')
        
        # Calculate weighted average
        total_weighted = Decimal('0')
        total_coefficients = Decimal('0')
        
        for grade in grades:
            if grade.weighted_grade:
                total_weighted += grade.weighted_grade
                total_coefficients += Decimal(str(grade.subject.get_coefficient_for_track(class_section.class_level.name)))
        
        average = (total_weighted / total_coefficients) if total_coefficients > 0 else None
        
        # Get mention
        mention = "Non noté"
        if average:
            if average >= Decimal('16.0'): mention = "Très Bien"
            elif average >= Decimal('14.0'): mention = "Bien"
            elif average >= Decimal('12.0'): mention = "Assez Bien"
            elif average >= Decimal('9.5'): mention = "Passable"
            else: mention = "Échec"
        
        student_rankings.append({
            'student': student,
            'assignment': assignment,
            'average': average,
            'mention': mention,
            'total_weighted': total_weighted
        })
    
    # Sort by average (highest first)
    student_rankings.sort(key=lambda x: x['average'] or Decimal('0'), reverse=True)
    
    # Add ranking position
    for i, ranking in enumerate(student_rankings, 1):
        ranking['position'] = i
    
    # Calculate statistics
    total_students = len(student_rankings)
    valid_averages = [r['average'] for r in student_rankings if r['average']]
    class_average = sum(valid_averages) / len(valid_averages) if valid_averages else 0
    successful_students = len([r for r in student_rankings if r['mention'] not in ['Échec', 'Non noté']])
    
    context = {
        'class_section': class_section,
        'student_rankings': student_rankings,
        'trimester': trimester,
        'current_year': current_year,
        'total_students': total_students,
        'class_average': class_average,
        'successful_students': successful_students,
    }
    return render(request, 'grades/class_ranking.html', context)