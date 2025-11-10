from django.shortcuts import render, get_object_or_404
from .models import AcademicYear, ClassSection, ClassLevel, Subject
from students.models import Student
from decimal import Decimal
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count
from django.http import HttpResponseRedirect
from django.urls import reverse
from grades.models import Grade



from .forms import ClassSectionForm, SubjectForm
@login_required
def promotion_execute(request):
    """Step 3: Execute the promotion and create new class assignments"""
    year_from_id = request.session.get('promotion_year_from')
    year_to_id = request.session.get('promotion_year_to')
    student_decisions_data = request.session.get('student_decisions', [])
    
    if not year_from_id or not year_to_id or not student_decisions_data:
        return redirect('promotion_wizard')
    
    year_from = get_object_or_404(AcademicYear, id=year_from_id)
    year_to = get_object_or_404(AcademicYear, id=year_to_id)
    
    # Get or create next year classes
    next_year_classes = create_next_year_classes(year_from, year_to)
    
    if request.method == 'POST' and 'execute_promotion' in request.POST:
        promoted_count = 0
        repeated_count = 0
        
        # Create promotion log
        promotion_log = PromotionLog.objects.create(
            academic_year_from=year_from,
            academic_year_to=year_to,
            created_by=request.user
        )
        
        for decision_data in student_decisions_data:
            student = get_object_or_404(Student, id=decision_data['student_id'])
            class_from = get_object_or_404(ClassSection, id=decision_data['class_from_id'])
            decision = decision_data['decision']
            annual_average = Decimal(str(decision_data['annual_average'])) if decision_data['annual_average'] else None
            
            # Determine next class based on decision and current level
            class_to = determine_next_class(class_from, decision, next_year_classes)
            
            if class_to:
                # Close current assignment
                current_assignment = StudentClassAssignment.objects.filter(
                    student=student,
                    academic_year=year_from,
                    status='active'
                ).first()
                
                if current_assignment:
                    current_assignment.status = 'completed'
                    current_assignment.save()
                
                # Create new assignment
                next_roll = StudentClassAssignment.objects.filter(
                    class_section=class_to,
                    academic_year=year_to
                ).count() + 1
                
                StudentClassAssignment.objects.create(
                    student=student,
                    class_section=class_to,
                    academic_year=year_to,
                    roll_number=next_roll,
                    status='active'
                )
                
                # Track promotion decision
                StudentPromotion.objects.create(
                    student=student,
                    academic_year_from=year_from,
                    academic_year_to=year_to,
                    class_from=class_from,
                    class_to=class_to,
                    decision=decision,
                    final_average=annual_average
                )
                
                if decision == 'promoted':
                    promoted_count += 1
                else:
                    repeated_count += 1
        
        # Update promotion log counts
        promotion_log.promoted_count = promoted_count
        promotion_log.repeated_count = repeated_count
        promotion_log.save()
        
        # Clear session data
        request.session.pop('promotion_year_from', None)
        request.session.pop('promotion_year_to', None)
        request.session.pop('student_decisions', None)
        
        messages.success(request, f"🎉 Promotion exécutée avec succès! {promoted_count} promus, {repeated_count} redoublants.")
        return redirect('promotion_report', log_id=promotion_log.id)
    
    context = {
        'year_from': year_from,
        'year_to': year_to,
        'student_decisions_count': len(student_decisions_data),
        'next_year_classes': next_year_classes,
        'promoted_count': len([sd for sd in student_decisions_data if sd['decision'] == 'promoted']),
        'repeated_count': len([sd for sd in student_decisions_data if sd['decision'] == 'repeated']),
    }
    return render(request, 'school/promotion_execute.html', context)

def create_next_year_classes(year_from, year_to):
    """Create classes for next academic year based on current year"""
    next_year_classes = []
    
    for current_class in ClassSection.objects.filter(academic_year=year_from):
        # Determine next class level
        next_level = get_next_class_level(current_class.class_level.name)
        
        if next_level:
            class_level = ClassLevel.objects.get(name=next_level)
            
            # Create or get next year class
            class_name = generate_next_class_name(current_class.name, next_level)
            next_class, created = ClassSection.objects.get_or_create(
                name=class_name,
                academic_year=year_to,
                defaults={
                    'class_level': class_level,
                    'capacity': current_class.capacity
                }
            )
            next_year_classes.append(next_class)
    
    return next_year_classes

def get_next_class_level(current_level):
    """Determine the next class level in Malian system"""
    progression_map = {
        '9ème année': '10ème année',
        '10ème année': '11ème année',  # Admin will specify stream
        '11ème Lettre': 'TLL',  # Default progression
        '11ème Science': 'TSE',  # Default progression
        '11ème SES': 'TSS',  # Default progression
        # Terminale levels are final
    }
    return progression_map.get(current_level)

def generate_next_class_name(current_name, next_level):
    """Generate appropriate class name for next level"""
    # Simple logic - can be enhanced
    if 'Terminale' in current_name:
        return f"Diplômés {current_name.split()[-1]}"  # Graduated class
    else:
        return f"{next_level} {current_name.split()[-1]}"
@login_required
def add_subject(request):
    if request.method == 'POST':
        form = SubjectForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Matière ajoutée avec succès!")
            return redirect('class_management')
    else:
        form = SubjectForm()
    
    context = {
        'form': form,
        'action': 'Ajouter'
    }
    return render(request, 'school/subject_form.html', context)

def edit_subject(request, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)
    
    if request.method == 'POST':
        form = SubjectForm(request.POST, instance=subject)
        if form.is_valid():
            form.save()
            messages.success(request, f"Matière {subject.name} modifiée avec succès!")
            return redirect('class_management')
    else:
        form = SubjectForm(instance=subject)
    
    context = {
        'form': form,
        'subject': subject,
        'action': 'Modifier'
    }
    return render(request, 'school/subject_form.html', context)


@login_required
def class_management(request):
    current_year = AcademicYear.objects.filter(is_current=True).first()
    classes = ClassSection.objects.filter(academic_year=current_year).select_related('class_level')
    
    context = {
        'classes': classes,
        'current_year': current_year,
        'total_classes': classes.count(),
    }
    return render(request, 'school/class_management.html', context)

def add_class(request):
    if request.method == 'POST':
        form = ClassSectionForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Classe créée avec succès!")
            return redirect('class_management')
    else:
        form = ClassSectionForm(initial={'academic_year': AcademicYear.objects.filter(is_current=True).first()})
    
    context = {
        'form': form,
        'action': 'Ajouter'
    }
    return render(request, 'school/class_form.html', context)

def edit_class(request, class_id):
    class_section = get_object_or_404(ClassSection, id=class_id)
    
    if request.method == 'POST':
        form = ClassSectionForm(request.POST, instance=class_section)
        if form.is_valid():
            form.save()
            messages.success(request, f"Classe {class_section.name} modifiée avec succès!")
            return redirect('class_management')
    else:
        form = ClassSectionForm(instance=class_section)
    
    context = {
        'form': form,
        'class_section': class_section,
        'action': 'Modifier'
    }
    return render(request, 'school/class_form.html', context)
@login_required
def login_view(request):
    try:
        if request.method == 'POST':
            form = AuthenticationForm(request, data=request.POST)
            if form.is_valid():
                username = form.cleaned_data.get('username')
                password = form.cleaned_data.get('password')
                user = authenticate(username=username, password=password)
                if user is not None:
                    login(request, user)
                    return redirect('dashboard')
        else:
            form = AuthenticationForm()
        return render(request, 'school/login.html', {'form': form})
    except Exception as e:
        messages.error(request, f"Erreur lors du chargement: {str(e)}")
        return redirect('dashboard')

@login_required
def dashboard(request):
    try:
        current_year = AcademicYear.objects.filter(is_current=True).first()
        
        context = {
            'current_year': current_year,
            'total_students': Student.objects.count(),
            'total_classes': ClassSection.objects.filter(academic_year=current_year).count() if current_year else 0,
            'total_teachers': 0,
            'recent_classes': ClassSection.objects.filter(
        academic_year=current_year
    ).select_related('class_level', 'academic_year')[:5]
        }
        return render(request, 'school/dashboard.html', context)
    except Exception as e:
        messages.error(request, f"Erreur lors du chargement: {str(e)}")
        return redirect('dashboard')

@login_required
def classes_list(request):
    try:
        current_year = AcademicYear.objects.filter(is_current=True).first()
        classes = ClassSection.objects.filter(
        academic_year=current_year
        ).select_related('class_level', 'academic_year').order_by('class_level', 'name')  # ADD THIS    
        # Group classes by level
        classes_by_level = {}
        for class_section in classes:
            level_name = class_section.class_level.name
            if level_name not in classes_by_level:
                classes_by_level[level_name] = []
            classes_by_level[level_name].append(class_section)
        
        context = {
            'current_year': current_year,
            'classes_by_level': classes_by_level,
            'total_classes': classes.count()
        }
        return render(request, 'school/classes_list.html', context)
    except Exception as e:
        messages.error(request, f"Erreur lors du chargement: {str(e)}")
        return redirect('dashboard')

@login_required
def class_detail(request, class_id):
    #try:
    class_section = get_object_or_404(ClassSection, id=class_id)
    students = class_section.studentclassassignment_set.filter(status='active').select_related('student')
    
    # Get subjects for this class level
    subjects = Subject.objects.filter(class_level=class_section.class_level)
    
    context = {
        'class_section': class_section,
        'students': students,
        'subjects': subjects,
        'student_count': students.count()
    }
    return render(request, 'school/class_detail.html', context)
    #except Exception as e:
    #    messages.error(request, f"Erreur lors du chargement: {str(e)}")
    #   return redirect('dashboard')
@login_required
def promotion_wizard(request):
    """Main promotion wizard - step by step process"""
    current_year = AcademicYear.objects.filter(is_current=True).first()
    next_year = AcademicYear.objects.filter(start_date__gt=current_year.start_date).first() if current_year else None
    
    # Step 1: Year selection
    if request.method == 'POST' and 'set_years' in request.POST:
        year_from_id = request.POST.get('academic_year_from')
        year_to_id = request.POST.get('academic_year_to')
        # Save to session and proceed to next step
        request.session['promotion_year_from'] = year_from_id
        request.session['promotion_year_to'] = year_to_id
        return redirect('promotion_review')
    
    context = {
        'current_year': current_year,
        'next_year': next_year,
        'academic_years': AcademicYear.objects.all().order_by('-start_date'),
    }
    return render(request, 'school/promotion_wizard.html', context)

@login_required
def promotion_review(request):
    """Step 2: Review and adjust promotion decisions"""
    year_from_id = request.session.get('promotion_year_from')
    year_to_id = request.session.get('promotion_year_to')
    
    if not year_from_id or not year_to_id:
        return redirect('promotion_wizard')
    
    year_from = get_object_or_404(AcademicYear, id=year_from_id)
    year_to = get_object_or_404(AcademicYear, id=year_to_id)
    
    # Get all students from current year with their averages
    student_decisions = []
    classes = ClassSection.objects.filter(academic_year=year_from)
    
    for class_section in classes:
        students = class_section.studentclassassignment_set.filter(status='active').select_related('student')
        
        for assignment in students:
            student = assignment.student
            # Calculate annual average
            annual_average = calculate_student_annual_average(student, year_from)
            
            # Automatic promotion decision
            decision = 'promoted' if annual_average and annual_average >= Decimal('9.5') else 'repeated'
            
            student_decisions.append({
                'student': student,
                'class_from': class_section,
                'annual_average': annual_average,
                'decision': decision,
                'assignment': assignment,
            })
    
    # Handle manual decision overrides
    if request.method == 'POST' and 'update_decisions' in request.POST:
        for student_decision in student_decisions:
            student_id = student_decision['student'].id
            new_decision = request.POST.get(f'decision_{student_id}')
            if new_decision in ['promoted', 'repeated']:
                student_decision['decision'] = new_decision
        
        request.session['student_decisions'] = [
            {
                'student_id': sd['student'].id,
                'class_from_id': sd['class_from'].id,
                'decision': sd['decision'],
                'annual_average': float(sd['annual_average']) if sd['annual_average'] else None
            }
            for sd in student_decisions
        ]
        return redirect('promotion_execute')
    
    context = {
        'year_from': year_from,
        'year_to': year_to,
        'student_decisions': student_decisions,
        'total_students': len(student_decisions),
        'promoted_count': len([sd for sd in student_decisions if sd['decision'] == 'promoted']),
        'repeated_count': len([sd for sd in student_decisions if sd['decision'] == 'repeated']),
    }
    return render(request, 'school/promotion_review.html', context)

def calculate_student_annual_average(student, academic_year):
    """Calculate student's annual average across all subjects"""
    grades = Grade.objects.filter(
        student=student,
        academic_year=academic_year
    ).select_related('subject')
    
    if not grades.exists():
        return None
    
    total_weighted = Decimal('0')
    total_coefficients = Decimal('0')
    
    # Group by subject and calculate annual average per subject
    subjects_grades = {}
    for grade in grades:
        if grade.subject.name not in subjects_grades:
            subjects_grades[grade.subject.name] = []
        subjects_grades[grade.subject.name].append(grade)
    
    for subject_name, subject_grades in subjects_grades.items():
        # Calculate subject annual average
        valid_grades = [g.final_grade for g in subject_grades if g.final_grade]
        if valid_grades:
            subject_average = sum(valid_grades) / len(valid_grades)
            coefficient = subject_grades[0].subject.coefficient
            total_weighted += subject_average * Decimal(str(coefficient))
            total_coefficients += Decimal(str(coefficient))
    
    return total_weighted / total_coefficients if total_coefficients > 0 else None