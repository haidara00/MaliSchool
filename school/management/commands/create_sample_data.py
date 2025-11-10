from django.core.management.base import BaseCommand
from school.models import AcademicYear, ClassLevel, Subject, ClassSection, SchoolInformation
from students.models import Student, StudentClassAssignment
from grades.models import Grade
from decimal import Decimal
import random
from datetime import date

class Command(BaseCommand):
    help = 'Create comprehensive sample data for testing'
    
    def handle(self, *args, **options):
        self.stdout.write('Creating sample data...')
        
        # Create School Information
        school, created = SchoolInformation.objects.get_or_create(
            is_active=True,
            defaults={
                'name': 'Lycée Public de Bamako',
                'address': 'BP 123 Bamako, Mali',
                'phone': '+223 20 21 22 23',
                'email': 'contact@lyceebamako.ml',
                'academie': 'Académie de Bamako',
                'circonscription': 'Circonscription de Bamako',
                'principal_name': 'Dr. Mamadou Diarra',
            }
        )
        
        # Create Academic Year
        current_year, created = AcademicYear.objects.get_or_create(
            name='2024-2025',
            defaults={
                'start_date': date(2024, 9, 1),
                'end_date': date(2025, 6, 30),
                'is_current': True
            }
        )
        
        # Create Class Levels
        levels_data = [
            '1ère année', '2ème année', '3ème année', '4ème année', '5ème année', '6ème année',
            '7ème année', '8ème année', '9ème année', '10ème année', 
            '11ème Lettre', '11ème Science', '11ème SES',
            'TSE', 'TSEX', 'TLL', 'TAL', 'TSS', 'TSCO'
        ]
        
        for level_name in levels_data:
            ClassLevel.objects.get_or_create(name=level_name)
        
        # Create Terminale Classes
        terminale_classes = [
            ('Terminale A', 'TSE'),
            ('Terminale B', 'TSEX'), 
            ('Terminale C', 'TLL'),
            ('Terminale D', 'TSS'),
        ]
        
        for class_name, level_name in terminale_classes:
            class_level = ClassLevel.objects.get(name=level_name)
            class_section, created = ClassSection.objects.get_or_create(
                name=class_name,
                academic_year=current_year,
                defaults={
                    'class_level': class_level,
                    'capacity': 40
                }
            )
            
            # Create subjects for this class level with SINGLE coefficients
            if level_name == 'TSE':
                subjects_data = [
                    ('Mathématiques', 4), ('Physique-Chimie', 4), ('SVT', 3),
                    ('Français', 3), ('Philosophie', 2), ('Anglais', 2),
                    ('Histoire-Géo', 2), ('EPS', 1), ('Conduit', 1)
                ]
            elif level_name == 'TSEX':
                subjects_data = [
                    ('Mathématiques', 3), ('Physique-Chimie', 4), ('SVT', 4),
                    ('Français', 3), ('Philosophie', 2), ('Anglais', 2),
                    ('Histoire-Géo', 2), ('EPS', 1), ('Conduit', 1)
                ]
            else:
                subjects_data = [
                    ('Français', 4), ('Philosophie', 4), ('Histoire-Géo', 3),
                    ('Anglais', 3), ('Mathématiques', 2), ('EPS', 1), ('Conduit', 1)
                ]
            
            for subject_name, coefficient in subjects_data:
                Subject.objects.get_or_create(
                    name=subject_name,
                    class_level=class_level,
                    defaults={
                        'coefficient': coefficient,  # SINGLE coefficient
                        'teacher_name': f'Prof. {subject_name}'
                    }
                )
            
            # Create students for this class
            self.create_students_for_class(class_section, 15)
        
        self.stdout.write(
            self.style.SUCCESS('✅ Sample data created successfully!')
        )
    
    def create_students_for_class(self, class_section, num_students):
        """Create sample students for a class"""
        first_names = ['Aïcha', 'Fatoumata', 'Mariam', 'Kadiatou', 'Oumou', 'Aminata', 
                      'Mohamed', 'Moussa', 'Boubacar', 'Amadou', 'Sekou', 'Lamine']
        last_names = ['Diarra', 'Traoré', 'Keita', 'Konaté', 'Cissé', 'Sissoko', 
                     'Coulibaly', 'Diallo', 'Ba', 'Sarr', 'Camara', 'Touré']
        
        for i in range(1, num_students + 1):
            first_name = random.choice(first_names)
            last_name = random.choice(last_names)
            student_id = f"{class_section.academic_year.name[-2:]}{class_section.name[:3]}{i:03d}"
            
            student, created = Student.objects.get_or_create(
                student_id=student_id,
                defaults={
                    'first_name': first_name,
                    'last_name': last_name,
                    'date_of_birth': date(2005, random.randint(1, 12), random.randint(1, 28)),
                    'gender': 'F' if first_name in ['Aïcha', 'Fatoumata', 'Mariam', 'Kadiatou', 'Oumou', 'Aminata'] else 'M',
                    'place_of_birth': 'Bamako',
                    'parent_contact': f'+223 76 54 32 {i:02d}'
                }
            )
            
            # Assign student to class
            StudentClassAssignment.objects.get_or_create(
                student=student,
                academic_year=class_section.academic_year,
                defaults={
                    'class_section': class_section,
                    'roll_number': i,
                    'status': 'active'
                }
            )
            
            # Create sample grades for all trimesters - NO DUPLICATES
            self.create_sample_grades(student, class_section)
    
    def create_sample_grades(self, student, class_section):
        """Create sample grades for a student - NO DUPLICATES"""
        subjects = Subject.objects.filter(class_level=class_section.class_level)
        
        for trimester in [1, 2, 3]:
            for subject in subjects:
                # CRITICAL: Check if grade already exists to avoid duplicates
                if Grade.objects.filter(
                    student=student,
                    subject=subject,
                    academic_year=class_section.academic_year,
                    trimester=trimester
                ).exists():
                    continue  # SKIP - don't create duplicate!
                
                # Create realistic grades (better performance over time)
                base_grade = random.uniform(10, 16)
                improvement = (trimester - 1) * 0.5  # Improve each trimester
                
                note_devoir = Decimal(str(round(base_grade + random.uniform(-1, 2) + improvement, 2)))
                note_examen = Decimal(str(round(base_grade + random.uniform(-2, 1) + improvement, 2)))
                
                # Ensure grades are within bounds
                note_devoir = max(Decimal('0'), min(Decimal('20'), note_devoir))
                note_examen = max(Decimal('0'), min(Decimal('20'), note_examen))
                
                Grade.objects.create(
                    student=student,
                    subject=subject,
                    academic_year=class_section.academic_year,
                    trimester=trimester,
                    note_devoir=note_devoir,
                    note_examen=note_examen
                )