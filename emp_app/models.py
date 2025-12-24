# models.py
from django.db import models
from django.utils import timezone
from datetime import datetime, date
from django.core.exceptions import ValidationError

class Department(models.Model):
    name = models.CharField(max_length=50, null=False)
    location = models.CharField(max_length=100)
    
    def __str__(self):
        return self.name
    
    @property
    def employee_count(self):
        return self.employee_set.count()
    
    @property
    def total_salary(self):
        return self.employee_set.aggregate(total=models.Sum('salary'))['total'] or 0
    
    @property
    def avg_salary(self):
        return self.employee_set.aggregate(avg=models.Avg('salary'))['avg'] or 0
    
    @property
    def total_bonus(self):
        return self.employee_set.aggregate(total=models.Sum('bonus'))['total'] or 0
    
    @property
    def min_salary(self):
        return self.employee_set.aggregate(min=models.Min('salary'))['min'] or 0
    
    @property
    def max_salary(self):
        return self.employee_set.aggregate(max=models.Max('salary'))['max'] or 0

class Role(models.Model):
    name = models.CharField(max_length=50, null=False)
    
    def __str__(self):
        return self.name
    
    @property
    def employee_count(self):
        return self.employee_set.count()
    
    @property
    def avg_salary(self):
        return self.employee_set.aggregate(avg=models.Avg('salary'))['avg'] or 0
    
    @property
    def total_bonus(self):
        return self.employee_set.aggregate(total=models.Sum('bonus'))['total'] or 0
    
    @property
    def min_salary(self):
        return self.employee_set.aggregate(min=models.Min('salary'))['min'] or 0
    
    @property
    def max_salary(self):
        return self.employee_set.aggregate(max=models.Max('salary'))['max'] or 0

class Employee(models.Model):
    first_name = models.CharField(max_length=50, null=False)
    last_name = models.CharField(max_length=50)
    dept = models.ForeignKey(Department, on_delete=models.CASCADE)
    salary = models.IntegerField(default=0)
    bonus = models.IntegerField(default=0)
    role = models.ForeignKey(Role, on_delete=models.CASCADE)
    phone = models.IntegerField(default=0)
    hire_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def total_compensation(self):
        return self.salary + self.bonus
    
    @property
    def employment_duration(self):
        today = timezone.now().date()
        delta = today - self.hire_date
        years = delta.days // 365
        months = (delta.days % 365) // 30
        if years > 0:
            return f"{years} year{'s' if years > 1 else ''}, {months} month{'s' if months > 1 else ''}"
        else:
            return f"{months} month{'s' if months > 1 else ''}"
    
    @property
    def formatted_phone(self):
        if self.phone:
            phone_str = str(self.phone)
            if len(phone_str) == 10:
                return f"{phone_str[:5]} {phone_str[5:]}"
        return self.phone
    
    @property
    def attendance_count(self):
        return self.attendance_set.count()
    
    @property
    def present_days(self):
        return self.attendance_set.filter(status='present').count()
    
    @property
    def absent_days(self):
        return self.attendance_set.filter(status='absent').count()
    
    @property
    def attendance_percentage(self):
        total = self.attendance_count
        if total == 0:
            return 0
        present = self.present_days
        return round((present / total) * 100, 2)
    
    class Meta:
        ordering = ['-created_at']

class Attendance(models.Model):
    ATTENDANCE_STATUS = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('half_day', 'Half Day'),
        ('leave', 'Leave'),
        ('holiday', 'Holiday'),
    ]
    
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    date = models.DateField(default=date.today)
    check_in = models.TimeField(null=True, blank=True)  # FIXED: Changed 'blan' to 'blank'
    check_out = models.TimeField(null=True, blank=True)  # FIXED: Changed 'blan' to 'blank'
    status = models.CharField(max_length=20, choices=ATTENDANCE_STATUS, default='present')
    hours_worked = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date', 'employee__first_name']
        unique_together = ['employee', 'date']  # One attendance per employee per day
        verbose_name_plural = 'Attendance Records'
    
    def __str__(self):
        return f"{self.employee.full_name} - {self.date} ({self.status})"
    
    def clean(self):
        # Validate that check_out is after check_in
        if self.check_in and self.check_out:
            if self.check_out <= self.check_in:
                raise ValidationError('Check-out time must be after check-in time')
    
    def save(self, *args, **kwargs):
        # Calculate hours worked if both check_in and check_out are present
        if self.check_in and self.check_out:
            # Convert time to datetime for calculation
            from datetime import datetime
            check_in_dt = datetime.combine(self.date, self.check_in)
            check_out_dt = datetime.combine(self.date, self.check_out)
            
            # Calculate difference in hours
            time_diff = check_out_dt - check_in_dt
            self.hours_worked = time_diff.total_seconds() / 3600  # Convert to hours
            
            # Automatically set status to 'present' if hours worked > 0
            if self.hours_worked > 0 and self.status == 'absent':
                self.status = 'present'
        
        super().save(*args, **kwargs)
    
    @property
    def is_present(self):
        return self.status == 'present'
    
    @property
    def is_absent(self):
        return self.status == 'absent'
    
    @property
    def is_late(self):
        return self.status == 'late'
    
    @property
    def formatted_hours(self):
        if self.hours_worked == 0:
            return "0 hrs"
        
        hours = int(self.hours_worked)
        minutes = int((self.hours_worked - hours) * 60)
        
        if minutes > 0:
            return f"{hours}h {minutes}m"
        return f"{hours}h"