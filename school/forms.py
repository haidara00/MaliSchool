from django import forms
from .models import ClassSection, ClassLevel, AcademicYear
from .models import Subject

class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ['name', 'class_level', 'coefficient', 'teacher_name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Mathématiques'}),
            'class_level': forms.Select(attrs={'class': 'form-control'}),
            'coefficient': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 10}),
            'teacher_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Prof. Diallo'}),
        }
        labels = {
            'name': 'Nom de la Matière',
            'class_level': 'Niveau de Classe',
            'coefficient': 'Coefficient',
            'teacher_name': 'Enseignant',
        }

class ClassSectionForm(forms.ModelForm):
    class Meta:
        model = ClassSection
        fields = ['name', 'class_level', 'academic_year', 'capacity']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'class_level': forms.Select(attrs={'class': 'form-control'}),
            'academic_year': forms.Select(attrs={'class': 'form-control'}),
            'capacity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 100}),
        }
        labels = {
            'name': 'Nom de la Classe',
            'class_level': 'Niveau',
            'academic_year': 'Année Scolaire',
            'capacity': 'Capacité Maximum',
        }