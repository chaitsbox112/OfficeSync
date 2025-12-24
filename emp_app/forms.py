# forms.py
from django import forms
from .models import Employee, Department, Role, Attendance

from django.core.exceptions import ValidationError
from datetime import datetime, date

class EmployeeForm(forms.ModelForm):
    """Form for creating and editing employees"""
    
    class Meta:
        model = Employee
        fields = ['first_name', 'last_name', 'dept', 'salary', 'bonus', 'role', 'phone', 'hire_date']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter first name',
                'required': True
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter last name'
            }),
            'dept': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'salary': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'required': True
            }),
            'bonus': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'role': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'phone': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter 10-digit phone number'
            }),
            'hire_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
                'required': True
            }),
        }
        labels = {
            'first_name': 'First Name',
            'last_name': 'Last Name',
            'dept': 'Department',
            'salary': 'Salary (₹)',
            'bonus': 'Bonus (₹)',
            'role': 'Role/Position',
            'phone': 'Phone Number',
            'hire_date': 'Hire Date',
        }
        help_texts = {
            'phone': 'Enter 10-digit phone number without country code',
            'bonus': 'Optional bonus amount',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set initial values if needed
        if not self.instance.pk:  # For new employees
            self.fields['bonus'].initial = 0
            self.fields['salary'].initial = 0
    
    def clean_first_name(self):
        first_name = self.cleaned_data.get('first_name')
        if not first_name:
            raise ValidationError('First name is required')
        return first_name.strip()
    
    def clean_last_name(self):
        last_name = self.cleaned_data.get('last_name')
        if last_name:
            return last_name.strip()
        return last_name
    
    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone:
            phone_str = str(phone)
            if len(phone_str) != 10:
                raise ValidationError('Phone number must be exactly 10 digits')
            if not phone_str.isdigit():
                raise ValidationError('Phone number must contain only digits')
        return phone
    
    def clean_salary(self):
        salary = self.cleaned_data.get('salary')
        if salary is None:
            raise ValidationError('Salary is required')
        if salary < 0:
            raise ValidationError('Salary cannot be negative')
        return salary
    
    def clean_bonus(self):
        bonus = self.cleaned_data.get('bonus')
        if bonus is None:
            bonus = 0
        if bonus < 0:
            raise ValidationError('Bonus cannot be negative')
        return bonus
    
    def clean_hire_date(self):
        hire_date = self.cleaned_data.get('hire_date')
        if not hire_date:
            raise ValidationError('Hire date is required')
        return hire_date

class DepartmentForm(forms.ModelForm):
    """Form for creating and editing departments"""
    
    class Meta:
        model = Department
        fields = ['name', 'location']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter department name',
                'required': True
            }),
            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter department location',
                'required': True
            }),
        }
        labels = {
            'name': 'Department Name',
            'location': 'Location',
        }
        help_texts = {
            'location': 'e.g., Floor 3, Building A, City Name',
        }
    
    def clean_name(self):
        name = self.cleaned_data.get('name')
        if not name:
            raise ValidationError('Department name is required')
        return name.strip()
    
    def clean_location(self):
        location = self.cleaned_data.get('location')
        if not location:
            raise ValidationError('Location is required')
        return location.strip()

class RoleForm(forms.ModelForm):
    """Form for creating and editing roles"""
    
    class Meta:
        model = Role
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter role name',
                'required': True
            }),
        }
        labels = {
            'name': 'Role Name',
        }
        help_texts = {
            'name': 'e.g., Software Engineer, Manager, Analyst',
        }
    
    def clean_name(self):
        name = self.cleaned_data.get('name')
        if not name:
            raise ValidationError('Role name is required')
        return name.strip()
    
class AttendanceForm(forms.ModelForm):
    #form for making attendance

    class Meta:
        model = Attendance
        fields = ['employee', 'date', 'check_in', 'check_out', 'status', 'remarks']
        widgets = {
            'employee': forms.Select(attrs = {
                'class': 'form-select',
                'required': True
            }),
            'date': forms.DateInput(attrs = {
                'class': 'form-control',
                'type': 'date',
                'required': True
            }),
            'check_in': forms.TimeInput(attrs = {
            'class' : 'form-control',
            'type': 'time'
            }),
            'status': forms.Select(attrs = {
                'class': 'form-select',
                'required': True
            }),
            'remarks': forms.Textarea(attrs = {
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter any remarks or notes'
            }),
        }
        labels = {
            'employee': 'Employee',
            'date': 'Date',
            'check_in': 'Check In Time',
            'check_out': 'Check Out Time',
            'status': 'Attendance Status',
            'remarks': 'Remarks',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # set default ate to today
        if not self.instance.pk and not self.data.get('date'):
            self.fields['date'].initial = date.today()

        # employee field show full names
        self.fields['employee'].label_from_instance = lambda obj: f"{obj.first_name} {obj.last_name}"
    
    def clean(self):
        cleaned_data = super().clean()
        employee = cleaned_data.get('employee')
        attendance_date = cleaned_data.get('date')
        check_in = cleaned_data.get('check_in')
        check_out = cleaned_data.get('check_out')


        # check for duplicate attendance for same employee on same day
        if employee and attendance_date:
            existing = Attendance.objects.filter(
                employee = employee,
                date = attendance_date
            ).exclude(pk = self.instance.pk if self.instance else None)

            if existing.exists():
                raise ValidationError(
                    f'Attendance for {employee.first_name} {employee.last_name} on {attendance_date} already exists.'
                )
        
        # validate check-out is after check-in
        if check_in and check_out and check_out <= check_in:
            raise ValidationError('Check-out time must be after check-in time')
        
        return cleaned_data
    

class BulkAttendanceForm(forms.Form):
    date = forms.DateField(
        widget = forms.DateInput(attrs = {
            'class': 'form-contol',
            'type': 'date',
            'required': True
        }),
        label = 'Date',
        initial = date.today
    )

    status = forms.ChoiceField(
        choices = Attendance.ATTENDANCE_STATUS,
        widget = forms.Select(attrs = {
            'class': 'form-select',
            'required': True
        }),
        label = 'Status for All Employees',
        required = 'present'
    )

    employees = forms.ModelMultipleChoiceField(
        queryset=Employee.objects.all(),
        widget = forms.SelectMultiple(attrs = {
            'class': 'form-control',
            'size': 10
        }),
        label = 'Select Employees',
        required = True
    )

    check_in = forms.TimeField(
        required = False,
        widget = forms.TimeInput(attrs = {
            'class': 'form-control',
            'type': 'time'
        }),
        label = 'Check In Time (Optional)'
    )

    check_out = forms.TimeField(
        required = False,
        widget = forms.TimeInput(attrs = {
            'class': 'form-control',
            'type': 'time'
        }),
        label = 'Check Out Time (optional)'
    )


