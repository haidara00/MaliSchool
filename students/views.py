from django.shortcuts import render, get_object_or_404
from django.db.models import Q
from .models import Student, StudentClassAssignment
from school.models import AcademicYear, ClassSection
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.contrib import messages

from .forms import StudentForm
from django.contrib import messages

def bulk_assign_class(request):
    if request.method == 'POST':
        student_ids = request.POST.getlist('student_ids')
        class_section_id = request.POST.get('class_section_id')
        academic_year_id = request.POST.get('academic_year_id')
        
        if not student_ids:
            messages.error(request, "Aucun élève sélectionné!")
            return redirect('students_list')
        
        if not class_section_id:
            messages.error(request, "Veuillez sélectionner une classe!")
            return redirect('students_list')
        
        # Get objects
        class_section = get_object_or_404(ClassSection, id=class_section_id)
        academic_year = get_object_or_404(AcademicYear, id=academic_year_id)
        
        # Process each student
        assigned_count = 0
        for student_id in student_ids:
            try:
                student = Student.objects.get(id=student_id)
                
                # Remove existing active assignment for this academic year
                StudentClassAssignment.objects.filter(
                    student=student,
                    academic_year=academic_year,
                    status='active'
                ).update(status='transferred')
                
                # Find next available roll number
                last_roll = StudentClassAssignment.objects.filter(
                    class_section=class_section,
                    academic_year=academic_year
                ).order_by('-roll_number').first()
                
                next_roll = (last_roll.roll_number + 1) if last_roll else 1
                
                # Create new assignment
                StudentClassAssignment.objects.create(
                    student=student,
                    class_section=class_section,
                    academic_year=academic_year,
                    roll_number=next_roll,
                    status='active'
                )
                
                assigned_count += 1
                
            except Student.DoesNotExist:
                continue
        
        messages.success(request, f"{assigned_count} élève(s) assigné(s) à {class_section.name}!")
        return redirect('students_list')
    
    return redirect('students_list')


@login_required
def students_list(request, class_id=None):
    current_year = AcademicYear.objects.filter(is_current=True).first()
    students = Student.objects.all().select_related()
    selected_class = None
    
    if class_id:
        selected_class = get_object_or_404(ClassSection, id=class_id)
        assignments = StudentClassAssignment.objects.filter(
            class_section=selected_class,
            status='active'
        ).select_related('student')
        students = [assignment.student for assignment in assignments]
        students = Student.objects.filter(id__in=[s.id for s in students])
    
    # Enhanced search functionality
    search_query = request.GET.get('search', '')
    search_type = request.GET.get('search_type', 'name')
    
    if search_query:
        if search_type == 'name':
            students = students.filter(
                Q(first_name__icontains=search_query) |
                Q(last_name__icontains=search_query)
            )
        elif search_type == 'id':
            students = students.filter(student_id__icontains=search_query)
        elif search_type == 'class':
            class_assignments = StudentClassAssignment.objects.filter(
                class_section__name__icontains=search_query,
                status='active',
                academic_year=current_year
            ).select_related('student')
            student_ids = [assignment.student.id for assignment in class_assignments]
            students = students.filter(id__in=student_ids)
    
    # Get class info for each student
    student_data = []
    for student in students:
        current_assignment = student.studentclassassignment_set.filter(
            academic_year=current_year,
            status='active'
        ).select_related('class_section').first()
        
        student_data.append({
            'student': student,
            'current_class': current_assignment.class_section if current_assignment else None
        })
    
    context = {
        'student_data': student_data,
        'current_year': current_year,
        'selected_class': selected_class,
        'search_query': search_query,
        'search_type': search_type,
        'total_students': len(student_data),
    }
    return render(request, 'students/students_list.html', context)
@login_required
def delete_student(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    
    if request.method == 'POST':
        student_name = f"{student.first_name} {student.last_name}"
        student.delete()
        messages.success(request, f"Élève {student_name} supprimé avec succès!")
        return redirect('students_list')
    
    # GET request - show confirmation page
    context = {
        'student': student,
    }
    return render(request, 'students/student_confirm_delete.html', context)
@login_required
def add_student(request):
    if request.method == 'POST':
        form = StudentForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('students_list')
    else:
        form = StudentForm()
    current_year = AcademicYear.objects.filter(is_current=True).first()
    students = Student.objects.all()
    selected_class = None
    class_id = None
    if class_id:
        selected_class = get_object_or_404(ClassSection, id=class_id)
        assignments = StudentClassAssignment.objects.filter(
            class_section=selected_class,
            status='active'
        ).select_related('student')
        students = [assignment.student for assignment in assignments]
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        students = students.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(student_id__icontains=search_query)
        )
    
    context = {
        'students': students,
        'current_year': current_year,
        'selected_class': selected_class,
        'search_query': search_query,
    }

    return render(request, 'students/student_form.html', {'form': form})

@login_required
def student_detail(request, student_id):
    
    student = get_object_or_404(Student, id=student_id)
    current_year = AcademicYear.objects.filter(is_current=True).first()
    
    # Get current class assignment
    current_assignment = student.studentclassassignment_set.filter(
        academic_year=current_year,
        status='active'
    ).first()
    
    # Get grades for current year
    from grades.models import Grade
    grades = Grade.objects.filter(
        student=student,
        academic_year=current_year
    ).select_related('subject').order_by('trimester', 'subject__name')
    
    # Organize grades by trimester and subject
    grades_by_trimester = {}
    for grade in grades:
        if grade.trimester not in grades_by_trimester:
            grades_by_trimester[grade.trimester] = {}
        grades_by_trimester[grade.trimester][grade.subject.name] = grade
    
    context = {
        'student': student,
        'current_assignment': current_assignment,
        'grades_by_trimester': grades_by_trimester,
        'current_year': current_year,
    }
    return render(request, 'students/student_detail.html', context)

def edit_student(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    
    if request.method == 'POST':
        form = StudentForm(request.POST, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, f"Élève {student.first_name} {student.last_name} modifié avec succès!")
            return redirect('student_detail', student_id=student.id)
    else:
        form = StudentForm(instance=student)
    
    context = {
        'form': form,
        'student': student,
        'action': 'Modifier'
    }
    return render(request, 'students/student_form.html', context)