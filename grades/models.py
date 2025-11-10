from django.db import models
from django.core.exceptions import ValidationError
from decimal import Decimal
from school.models import Subject, AcademicYear
from students.models import Student

class Grade(models.Model):
    TRIMESTER_CHOICES = [(1, 'Premier Trimestre'), (2, 'Deuxième Trimestre'), (3, 'Troisième Trimestre')]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE)
    trimester = models.IntegerField(choices=TRIMESTER_CHOICES, default=1)
    
    note_devoir = models.DecimalField(max_digits=4, decimal_places=2, verbose_name="Note de Devoir", null=True, blank=True)
    note_examen = models.DecimalField(max_digits=4, decimal_places=2, verbose_name="Note d'Examen", null=True, blank=True)
    
    # Auto-calculated
    final_grade = models.DecimalField(max_digits=4, decimal_places=2, verbose_name="Note Finale", null=True, blank=True, editable=False)
    weighted_grade = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Note Pondérée", null=True, blank=True, editable=False)
    
    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Note"
        verbose_name_plural = "Notes"
        unique_together = ['student', 'subject', 'academic_year', 'trimester']  # CRITICAL FIX
        ordering = ['student__last_name', 'student__first_name']
    
    def __str__(self):
        return f"{self.student} - {self.subject} - T{self.trimester} - {self.final_grade}"
    
    def clean(self):
        """Data validation to prevent impossible grades"""
        max_grade = 10 if self.subject.class_level.grading_scale == '0-10' else 20
        
        if self.note_devoir and (self.note_devoir < 0 or self.note_devoir > max_grade):
            raise ValidationError(f"La note de devoir doit être entre 0 et {max_grade}.")
        
        if self.note_examen and (self.note_examen < 0 or self.note_examen > max_grade):
            raise ValidationError(f"La note d'examen doit être entre 0 et {max_grade}.")
        
        # Check for duplicate grades
        duplicate = Grade.objects.filter(
            student=self.student,
            subject=self.subject,
            academic_year=self.academic_year,
            trimester=self.trimester
        ).exclude(pk=self.pk)
        
        if duplicate.exists():
            raise ValidationError("Une note existe déjà pour cet élève, cette matière, cette année et ce trimestre.")
    
    def get_student_track(self):
        assignment = self.student.studentclassassignment_set.filter(academic_year=self.academic_year).first()
        return assignment.class_section.class_level.name if assignment else None
    
    def calculate_final_grade(self):
        if self.note_devoir is None or self.note_examen is None:
            return None
        
        devoir = Decimal(str(self.note_devoir))
        examen = Decimal(str(self.note_examen))
        
        if self.subject.class_level.grading_scale == '0-10':
            return (devoir + examen) / Decimal('2')
        else:
            return (Decimal('2') * examen + devoir) / Decimal('3')
    
    def calculate_weighted_grade(self):
        final_grade = self.calculate_final_grade()
        if final_grade is None:
            return None
        
        # Use single coefficient
        coefficient = self.subject.coefficient
        return final_grade * Decimal(str(coefficient))
    
    def get_mention(self):
        if self.final_grade is None:
            return None
        
        final_grade = Decimal(str(self.final_grade))
        
        if self.subject.class_level.grading_scale == '0-10':
            if final_grade >= Decimal('9.0'): return "Très Bien"
            elif final_grade >= Decimal('8.0'): return "Bien"
            elif final_grade >= Decimal('7.0'): return "Assez Bien"
            elif final_grade >= Decimal('5.0'): return "Passable"
            else: return "Échec"
        else:
            if final_grade >= Decimal('16.0'): return "Très Bien"
            elif final_grade >= Decimal('14.0'): return "Bien"
            elif final_grade >= Decimal('12.0'): return "Assez Bien"
            elif final_grade >= Decimal('9.5'): return "Passable"
            else: return "Échec"
    
    def is_passing(self):
        if self.final_grade is None:
            return False
        
        passing_grade = Decimal('5.0') if self.subject.class_level.grading_scale == '0-10' else Decimal('9.5')
        return self.final_grade >= passing_grade
    
    def save(self, *args, **kwargs):
        self.clean()  # Run validation before saving
        self.final_grade = self.calculate_final_grade()
        self.weighted_grade = self.calculate_weighted_grade()
        super().save(*args, **kwargs)