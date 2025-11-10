from django.core.management.base import BaseCommand
from school.models import AcademicYear, ClassSection, Subject
from students.models import Student, StudentClassAssignment
from grades.models import Grade
from decimal import Decimal
import random

class Command(BaseCommand):
    help = 'Create sample grades for testing'
    
    def handle(self, *args, **options):
        current_year = AcademicYear.objects.filter(is_current=True).first()
        if not current_year:
            self.stdout.write(self.style.ERROR('No current academic year found'))
            return
        
        # Get a terminal class
        terminal_class = ClassSection.objects.filter(
            academic_year=current_year,
            class_level__name__in=['TSE', 'TSEX', 'TLL']
        ).first()
        
        if not terminal_class:
            self.stdout.write(self.style.ERROR('No terminal class found'))
            return
        
        students = Student.objects.filter(
            studentclassassignment__class_section=terminal_class,
            studentclassassignment__status='active'
        )
        
        subjects = Subject.objects.filter(class_level=terminal_class.class_level)
        
        for student in students:
            for subject in subjects:
                for trimester in [1, 2, 3]:
                    # Create realistic grades
                    note_devoir = Decimal(str(round(random.uniform(10, 18), 2)))
                    note_examen = Decimal(str(round(random.uniform(10, 18), 2)))
                    
                    Grade.objects.get_or_create(
                        student=student,
                        subject=subject,
                        academic_year=current_year,
                        trimester=trimester,
                        defaults={
                            'note_devoir': note_devoir,
                            'note_examen': note_examen
                        }
                    )
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully created sample grades for {students.count()} students')
        )