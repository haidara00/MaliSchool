from django.db import models
from django.core.exceptions import ValidationError
from decimal import Decimal
from django.contrib.auth.models import User
from students.models import Student

class SchoolInformation(models.Model):
    name = models.CharField(max_length=200, verbose_name="Nom de l'École")
    address = models.TextField(verbose_name="Adresse")
    phone = models.CharField(max_length=50, verbose_name="Téléphone", blank=True)
    email = models.EmailField(verbose_name="Email", blank=True)
    school_logo = models.ImageField(upload_to='school/', blank=True, null=True)
    ministere = models.CharField(max_length=200, default="Ministère de l'Éducation Nationale")
    academie = models.CharField(max_length=100, blank=True, verbose_name="Académie")
    circonscription = models.CharField(max_length=100, blank=True, verbose_name="Circonscription")
    principal_name = models.CharField(max_length=100, verbose_name="Nom du Directeur")
    principal_title = models.CharField(max_length=100, default="Le Directeur")
    is_active = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = "Information de l'École"
        verbose_name_plural = "Informations de l'École"
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if self.is_active:
            SchoolInformation.objects.filter(is_active=True).update(is_active=False)
        super().save(*args, **kwargs)

class AcademicYear(models.Model):
    name = models.CharField(max_length=20, unique=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = "Année Scolaire"
        verbose_name_plural = "Années Scolaires"
        ordering = ['-start_date']
    
    def __str__(self):
        return self.name
    
    def clean(self):
        if self.is_current:
            AcademicYear.objects.filter(is_current=True).update(is_current=False)
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

class ClassLevel(models.Model):
    LEVEL_CHOICES = [
        # Fundamental
        ('1ère année', '1ère année'), ('2ème année', '2ème année'), ('3ème année', '3ème année'),
        ('4ème année', '4ème année'), ('5ème année', '5ème année'), ('6ème année', '6ème année'),
        ('7ème année', '7ème année'), ('8ème année', '8ème année'), ('9ème année', '9ème année'),
        # Lycée
        ('10ème année', '10ème année'), ('11ème Lettre', '11ème Lettre'), 
        ('11ème Science', '11ème Science'), ('11ème SES', '11ème Science Économique et Sociale'),
        # Terminale
        ('TSE', 'Terminale Sciences Exactes'), ('TSEX', 'Terminale Sciences Expérimentales'),
        ('TLL', 'Terminale Langues et Littérature'), ('TAL', 'Terminale Arts et Lettres'),
        ('TSS', 'Terminale Sciences Sociales'), ('TSCO', 'Terminale Sciences Économiques'),
    ]
    
    name = models.CharField(max_length=30, choices=LEVEL_CHOICES, unique=True)
    grading_scale = models.CharField(max_length=10, choices=[('0-10', '0-10'), ('0-20', '0-20')])
    cycle = models.CharField(max_length=20, choices=[
        ('fondamental', 'Enseignement Fondamental'), ('lycee', 'Lycée')
    ])
    
    class Meta:
        verbose_name = "Niveau de Classe"
        verbose_name_plural = "Niveaux de Classe"
        ordering = ['name']
    
    def __str__(self):
        return self.get_name_display()
    
    def save(self, *args, **kwargs):
        fundamental_levels = ['1ère année', '2ème année', '3ème année', '4ème année', 
                             '5ème année', '6ème année', '7ème année', '8ème année', '9ème année']
        self.grading_scale = '0-10' if self.name in fundamental_levels else '0-20'
        self.cycle = 'fondamental' if self.name in fundamental_levels else 'lycee'
        super().save(*args, **kwargs)

class Subject(models.Model):
    name = models.CharField(max_length=100)
    class_level = models.ForeignKey(ClassLevel, on_delete=models.CASCADE)
    coefficient = models.IntegerField(default=1)  # SINGLE coefficient
    teacher_name = models.CharField(max_length=100, blank=True, verbose_name="Enseignant")
    
    class Meta:
        verbose_name = "Matière"
        verbose_name_plural = "Matières"
        unique_together = ['name', 'class_level']
    
    def __str__(self):
        return f"{self.name} - {self.class_level} (Coef: {self.coefficient})"

class ClassSection(models.Model):
    name = models.CharField(max_length=50)
    class_level = models.ForeignKey(ClassLevel, on_delete=models.CASCADE)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE)
    capacity = models.IntegerField(default=40)
    
    class Meta:
        verbose_name = "Classe"
        verbose_name_plural = "Classes"
        unique_together = ['name', 'academic_year']
    
    def __str__(self):
        return f"{self.name} - {self.academic_year}"
    
    def current_student_count(self):
        return self.studentclassassignment_set.filter(status='active').count()
    
class PromotionLog(models.Model):
    """Track promotion operations for audit trail"""
    academic_year_from = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name='promotions_from')
    academic_year_to = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name='promotions_to')
    promoted_count = models.IntegerField(default=0)
    repeated_count = models.IntegerField(default=0)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Journal de Promotion"
        verbose_name_plural = "Journaux de Promotion"

class StudentPromotion(models.Model):
    """Track individual student promotion decisions"""
    PROMOTION_CHOICES = [
        ('promoted', 'Promu'),
        ('repeated', 'Redoublant'),
        ('pending', 'En attente'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    academic_year_from = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name='student_promotions_from')
    academic_year_to = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name='student_promotions_to')
    class_from = models.ForeignKey(ClassSection, on_delete=models.CASCADE, related_name='promotions_from')
    class_to = models.ForeignKey(ClassSection, on_delete=models.CASCADE, related_name='promotions_to', null=True, blank=True)
    decision = models.CharField(max_length=20, choices=PROMOTION_CHOICES, default='pending')
    final_average = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    created_date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Promotion d'Élève"
        verbose_name_plural = "Promotions d'Élèves"
        unique_together = ['student', 'academic_year_from', 'academic_year_to']