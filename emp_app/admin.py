# admin.py
from django.contrib import admin
from .models import Employee, Department, Role,Attendance

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'location', 'employee_count', 'total_salary', 'avg_salary']
    search_fields = ['name', 'location']
    list_filter = ['name']

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ['name', 'employee_count', 'avg_salary', 'min_salary', 'max_salary']
    search_fields = ['name']

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ['first_name', 'last_name', 'dept', 'role', 'salary', 'bonus', 'phone', 'hire_date']
    list_filter = ['dept', 'role', 'hire_date']
    search_fields = ['first_name', 'last_name', 'phone']
    date_hierarchy = 'hire_date'
    ordering = ['-created_at']
    fieldsets = (
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'phone')
        }),
        ('Professional Information', {
            'fields': ('dept', 'role', 'salary', 'bonus', 'hire_date')
        }),
    )

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['employee', 'date', 'check_in', 'check_out', 'hours_worked']
    list_filter = ['date', 'status', 'employee__dept']
    search_fields = ['employee__first_name', 'employee__last_name', 'remarks']
    date_hierarchy = 'date'
    ordering = ['-date', 'employee__first_name']