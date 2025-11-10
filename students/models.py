from django.db import models
from django.core.exceptions import ValidationError
from decimal import Decimal

from school.models import AcademicYear, ClassSection

def generate_student_id():
    current_year = AcademicYear.objects.filter(is_current=True).first()
    year_suffix = current_year.name[-2:] if current_year else "24"
    last_student = Student.objects.filter(student_id__startswith=year_suffix).order_by('-student_id').first()
    
    if last_student:
        last_number = int(last_student.student_id[2:])
        new_number = last_number + 1
    else:
        new_number = 1
        
    return f"{year_suffix}{new_number:04d}"


class Student(models.Model):
    GENDER_CHOICES = [('M', 'Masculin'), ('F', 'Féminin')]
    
    student_id = models.CharField(max_length=20, unique=True, verbose_name="Matricule", default=generate_student_id)
    first_name = models.CharField(max_length=100, verbose_name="Prénom")
    last_name = models.CharField(max_length=100, verbose_name="Nom")
    date_of_birth = models.DateField(verbose_name="Date de Naissance")
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, verbose_name="Sexe")
    place_of_birth = models.CharField(max_length=100, verbose_name="Lieu de Naissance")
    parent_contact = models.CharField(max_length=100, verbose_name="Contact Parent")
    created_date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Élève"
        verbose_name_plural = "Élèves"
        ordering = ['last_name', 'first_name']
    
    def __str__(self):
        return f"{self.last_name} {self.first_name} ({self.student_id})"
    
    def get_current_class(self):
        current_assignment = self.studentclassassignment_set.filter(
            academic_year__is_current=True, status='active'
        ).first()
        return current_assignment.class_section if current_assignment else None
    
    def can_be_promoted(self, academic_year=None):
        from grades.models import Grade
        assignment = self.get_current_year_assignment(academic_year)
        if not assignment: return False
        
        grades = Grade.objects.filter(student=self, academic_year=assignment.academic_year)
        if not grades.exists(): return False
        
        failing_grades = grades.filter(final_grade__lt=(
            Decimal('5.0') if assignment.class_section.class_level.grading_scale == '0-10' else Decimal('9.5')
        ))
        return failing_grades.count() == 0

class StudentClassAssignment(models.Model):
    STATUS_CHOICES = [
        ('active', 'Actif'), ('completed', 'Terminé'), 
        ('transferred', 'Transféré'), ('repeated', 'Redoublant')
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    class_section = models.ForeignKey(ClassSection, on_delete=models.CASCADE)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE)
    roll_number = models.IntegerField(verbose_name="Numéro de Liste")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    enrollment_date = models.DateField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Inscription de Classe"
        verbose_name_plural = "Inscriptions de Classe"
        unique_together = [
            ['student', 'academic_year'],
            ['class_section', 'roll_number', 'academic_year']
        ]
        ordering = ['class_section', 'roll_number']
    
    def __str__(self):
        return f"{self.student} - {self.class_section}"