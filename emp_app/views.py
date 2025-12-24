# views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Sum, Avg, Min, Max, Q
from django.core.paginator import Paginator
from django.http import HttpResponse, JsonResponse
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.utils import timezone
from datetime import datetime, timedelta, date
import csv
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.forms import AuthenticationForm

from .models import Employee, Department, Role, Attendance
from .forms import EmployeeForm, DepartmentForm, RoleForm, AttendanceForm, BulkAttendanceForm


@login_required
def reports(request):
    """Generate and display reports"""
    # Basic statistics
    total_employees = Employee.objects.count()
    total_departments = Department.objects.count()
    total_roles = Role.objects.count()
    
    # Salary statistics
    salary_stats = Employee.objects.aggregate(
        total_salary=Sum('salary'),
        total_bonus=Sum('bonus'),
        avg_salary=Avg('salary')
    )
    
    # Today's attendance
    today = date.today()
    present_today = Attendance.objects.filter(date=today, status='present').count()
    
    context = {
        'stats': {
            'total_employees': total_employees,
            'total_departments': total_departments,
            'total_roles': total_roles,
            'total_salary': salary_stats['total_salary'] or 0,
            'total_bonus': salary_stats['total_bonus'] or 0,
            'avg_salary': salary_stats['avg_salary'] or 0,
            'present_today': present_today,
        }
    }
    
    return render(request, 'reports/reports.html', context)


@login_required
def export_employee_report(request):
    """Export employee report"""
    from django.http import HttpResponse
    response = HttpResponse("Employee report would be here")
    response['Content-Disposition'] = 'attachment; filename="employee_report.csv"'
    return response
# ======================
# AUTHENTICATION VIEWS
# ======================

class CustomLoginView(LoginView):
    """Custom login view"""
    template_name = 'auth/login.html'
    authentication_form = AuthenticationForm
    
    def form_valid(self, form):
        messages.success(self.request, 'Logged in successfully!')
        return super().form_valid(form)
    
    def form_invalid(self, form):
        messages.error(self.request, 'Invalid username or password.')
        return super().form_invalid(form)

class CustomLogoutView(LogoutView):
    """Custom logout view"""
    template_name = 'auth/logout.html'
    
    def dispatch(self, request, *args, **kwargs):
        messages.success(request, 'You have been successfully logged out.')
        return super().dispatch(request, *args, **kwargs)

@login_required
def logout_confirm(request):
    """Show logout confirmation page"""
    return render(request, 'auth/logout_confirm.html')
# ======================
# DASHBOARD VIEWS
# ======================

@login_required
def dashboard(request):
    """Main dashboard view with statistics and charts"""
    
    # Basic counts
    total_employees = Employee.objects.count()
    total_departments = Department.objects.count()
    total_roles = Role.objects.count()
    
    # Salary statistics
    salary_stats = Employee.objects.aggregate(
        total_salary=Sum('salary'),
        total_bonus=Sum('bonus'),
        avg_salary=Avg('salary')
    )
    
    # Today's attendance
    today = date.today()
    today_attendance = Attendance.objects.filter(date=today)
    present_today = today_attendance.filter(status='present').count()
    absent_today = today_attendance.filter(status='absent').count()
    late_today = today_attendance.filter(status='late').count()
    
    # Recent hires (last 30 days)
    thirty_days_ago = timezone.now().date() - timedelta(days=30)
    recent_hires = Employee.objects.filter(
        hire_date__gte=thirty_days_ago
    ).order_by('-hire_date')[:5]
    
    # Top earners
    top_earners = Employee.objects.order_by('-salary')[:5]
    
    # Department summary
    departments = Department.objects.all()
    department_summary = []
    for dept in departments:
        dept_employees = dept.employee_set.all()
        employee_count = dept_employees.count()
        if employee_count > 0:
            total_salary = dept_employees.aggregate(Sum('salary'))['salary__sum'] or 0
            avg_salary = dept_employees.aggregate(Avg('salary'))['salary__avg'] or 0
        else:
            total_salary = 0
            avg_salary = 0
        
        department_summary.append({
            'name': dept.name,
            'employee_count': employee_count,
            'total_salary': total_salary,
            'avg_salary': avg_salary
        })
    
    # Chart data for department distribution
    department_labels = []
    department_data = []
    for dept in departments:
        count = dept.employee_set.count()
        if count > 0:
            department_labels.append(dept.name)
            department_data.append(count)
    
    # Attendance chart data (last 7 days)
    attendance_labels = []
    present_data = []
    absent_data = []
    
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        attendance_labels.append(day.strftime('%a %d'))
        
        day_attendance = Attendance.objects.filter(date=day)
        present_data.append(day_attendance.filter(status='present').count())
        absent_data.append(day_attendance.filter(status='absent').count())
    
    context = {
        'total_employees': total_employees,
        'total_departments': total_departments,
        'total_roles': total_roles,
        'total_salary': salary_stats['total_salary'] or 0,
        'total_bonus': salary_stats['total_bonus'] or 0,
        'avg_salary': salary_stats['avg_salary'] or 0,
        'present_today': present_today,
        'absent_today': absent_today,
        'late_today': late_today,
        'recent_hires': recent_hires,
        'top_earners': top_earners,
        'department_summary': department_summary,
        'department_labels': department_labels,
        'department_data': department_data,
        'attendance_labels': attendance_labels,
        'present_data': present_data,
        'absent_data': absent_data,
    }
    
    return render(request, 'dashboard.html', context)

# ======================
# ATTENDANCE VIEWS
# ======================

class AttendanceListView(LoginRequiredMixin, ListView):
    """List all attendance records"""
    model = Attendance
    template_name = 'attendance/attendance_list.html'
    context_object_name = 'attendances'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Attendance.objects.select_related('employee').all()
        
        # Date filters
        from_date = self.request.GET.get('from_date')
        to_date = self.request.GET.get('to_date')
        
        if from_date:
            queryset = queryset.filter(date__gte=from_date)
        if to_date:
            queryset = queryset.filter(date__lte=to_date)
        
        # Employee filter
        employee_id = self.request.GET.get('employee')
        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)
        
        # Status filter
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        # Search
        search = self.request.GET.get('q')
        if search:
            queryset = queryset.filter(
                Q(employee__first_name__icontains=search) |
                Q(employee__last_name__icontains=search) |
                Q(remarks__icontains=search)
            )
        
        return queryset.order_by('-date', 'employee__first_name')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Add filter options
        context['all_employees'] = Employee.objects.all()
        context['status_choices'] = Attendance.ATTENDANCE_STATUS
        
        # Calculate summary statistics
        queryset = self.get_queryset()
        
        # Today's date for default filters
        today = date.today()
        start_of_month = today.replace(day=1)
        
        context['summary'] = {
            'present': queryset.filter(status='present').count(),
            'absent': queryset.filter(status='absent').count(),
            'late': queryset.filter(status='late').count(),
            'half_day': queryset.filter(status='half_day').count(),
            'leave': queryset.filter(status='leave').count(),
            'holiday': queryset.filter(status='holiday').count(),
        }
        
        return context

@login_required
def attendance_detail(request, pk):
    """View attendance details"""
    attendance = get_object_or_404(Attendance.objects.select_related('employee'), pk=pk)
    
    # Get employee's other attendance records
    employee_attendance = Attendance.objects.filter(
        employee=attendance.employee
    ).exclude(pk=pk).order_by('-date')[:10]
    
    context = {
        'attendance': attendance,
        'employee_attendance': employee_attendance,
    }
    
    return render(request, 'attendance/attendance_detail.html', context)

@login_required
def attendance_create(request):
    """Create new attendance record"""
    if request.method == 'POST':
        form = AttendanceForm(request.POST)
        if form.is_valid():
            attendance = form.save()
            messages.success(request, f'Attendance recorded for {attendance.employee.full_name} on {attendance.date}')
            return redirect('attendance_list')
    else:
        form = AttendanceForm()
    
    context = {
        'form': form,
        'employees': Employee.objects.all(),
    }
    
    return render(request, 'attendance/attendance_form.html', context)

@login_required
def attendance_edit(request, pk):
    """Edit existing attendance record"""
    attendance = get_object_or_404(Attendance, pk=pk)
    
    if request.method == 'POST':
        form = AttendanceForm(request.POST, instance=attendance)
        if form.is_valid():
            attendance = form.save()
            messages.success(request, f'Attendance updated for {attendance.employee.full_name} on {attendance.date}')
            return redirect('attendance_list')
    else:
        form = AttendanceForm(instance=attendance)
    
    context = {
        'form': form,
        'attendance': attendance,
        'employees': Employee.objects.all(),
    }
    
    return render(request, 'attendance/attendance_form.html', context)

@login_required
def attendance_delete(request, pk):
    """Delete attendance record"""
    attendance = get_object_or_404(Attendance, pk=pk)
    
    if request.method == 'POST':
        employee_name = attendance.employee.full_name
        date_str = attendance.date.strftime('%Y-%m-%d')
        attendance.delete()
        messages.success(request, f'Attendance for {employee_name} on {date_str} deleted successfully!')
        return redirect('attendance_list')
    
    context = {
        'object': attendance,
        'object_type': 'Attendance Record',
        'object_name': f"{attendance.employee.full_name} - {attendance.date}",
        'cancel_url': 'attendance_list',
    }
    
    return render(request, 'shared/delete_confirm.html', context)

@login_required
def bulk_attendance(request):
    """Mark attendance for multiple employees at once"""
    if request.method == 'POST':
        form = BulkAttendanceForm(request.POST)
        if form.is_valid():
            date = form.cleaned_data['date']
            status = form.cleaned_data['status']
            employees = form.cleaned_data['employees']
            check_in = form.cleaned_data['check_in']
            check_out = form.cleaned_data['check_out']
            
            count = 0
            for employee in employees:
                # Check if attendance already exists for this employee on this date
                existing = Attendance.objects.filter(
                    employee=employee,
                    date=date
                ).exists()
                
                if not existing:
                    attendance = Attendance(
                        employee=employee,
                        date=date,
                        status=status,
                        check_in=check_in,
                        check_out=check_out
                    )
                    attendance.save()
                    count += 1
                else:
                    messages.warning(request, f'Attendance for {employee.full_name} on {date} already exists')
            
            messages.success(request, f'Attendance marked for {count} employees on {date}')
            return redirect('attendance_list')
    else:
        form = BulkAttendanceForm()
    
    context = {
        'form': form,
    }
    
    return render(request, 'attendance/bulk_attendance.html', context)

@login_required
def mark_today_attendance(request):
    """Quick mark today's attendance for all employees"""
    today = date.today()
    employees = Employee.objects.all()
    default_status = 'present'
    
    count = 0
    already_marked = 0
    
    for employee in employees:
        # Check if attendance already exists for today
        existing = Attendance.objects.filter(
            employee=employee,
            date=today
        ).exists()
        
        if not existing:
            attendance = Attendance(
                employee=employee,
                date=today,
                status=default_status
            )
            attendance.save()
            count += 1
        else:
            already_marked += 1
    
    if count > 0:
        messages.success(request, f'Attendance marked for {count} employees today. {already_marked} were already marked.')
    else:
        messages.info(request, f'All {already_marked} employees already have attendance marked for today.')
    
    return redirect('attendance_list')

@login_required
def attendance_report(request):
    """Generate attendance report"""
    if request.method == 'GET':
        # Get filter parameters
        month = request.GET.get('month')
        year = request.GET.get('year')
        employee_id = request.GET.get('employee')
        dept_id = request.GET.get('department')
        
        # Set default to current month
        today = date.today()
        if not month:
            month = today.month
        if not year:
            year = today.year
        
        # Convert to integers
        month = int(month)
        year = int(year)
        
        # Get start and end dates for the month
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = date(year, month + 1, 1) - timedelta(days=1)
        
        # Get employees based on filters
        employees = Employee.objects.all()
        if employee_id:
            employees = employees.filter(id=employee_id)
        if dept_id:
            employees = employees.filter(dept_id=dept_id)
        
        # Get attendance data for each employee
        report_data = []
        for employee in employees:
            attendance_records = Attendance.objects.filter(
                employee=employee,
                date__range=[start_date, end_date]
            ).order_by('date')
            
            # Calculate statistics
            total_days = (end_date - start_date).days + 1
            present_days = attendance_records.filter(status='present').count()
            absent_days = attendance_records.filter(status='absent').count()
            leave_days = attendance_records.filter(status='leave').count()
            late_days = attendance_records.filter(status='late').count()
            half_days = attendance_records.filter(status='half_day').count()
            
            # Calculate attendance percentage
            if total_days > 0:
                attendance_percentage = (present_days / total_days) * 100
            else:
                attendance_percentage = 0
            
            report_data.append({
                'employee': employee,
                'total_days': total_days,
                'present_days': present_days,
                'absent_days': absent_days,
                'leave_days': leave_days,
                'late_days': late_days,
                'half_days': half_days,
                'attendance_percentage': round(attendance_percentage, 2),
                'records': attendance_records,
            })
        
        context = {
            'report_data': report_data,
            'month': month,
            'year': year,
            'start_date': start_date,
            'end_date': end_date,
            'employees': Employee.objects.all(),
            'departments': Department.objects.all(),
            'selected_employee': employee_id,
            'selected_department': dept_id,
        }
        
        return render(request, 'attendance/attendance_report.html', context)
    
    return render(request, 'attendance/attendance_report.html')

@login_required
def export_attendance_report(request):
    """Export attendance report to CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="attendance_report.csv"'
    
    writer = csv.writer(response)
    
    # Get filter parameters
    month = request.GET.get('month', date.today().month)
    year = request.GET.get('year', date.today().year)
    employee_id = request.GET.get('employee')
    dept_id = request.GET.get('department')
    
    # Convert to integers
    month = int(month)
    year = int(year)
    
    # Get start and end dates
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = date(year, month + 1, 1) - timedelta(days=1)
    
    # Header
    writer.writerow(['ATTENDANCE REPORT', f'Month: {month}/{year}', f'Generated: {date.today()}'])
    writer.writerow([])
    writer.writerow(['Employee ID', 'Name', 'Department', 'Role', 
                     'Total Days', 'Present', 'Absent', 'Leave', 'Late', 'Half Day', 
                     'Attendance %'])
    
    # Get employees
    employees = Employee.objects.all()
    if employee_id:
        employees = employees.filter(id=employee_id)
    if dept_id:
        employees = employees.filter(dept_id=dept_id)
    
    for employee in employees:
        attendance_records = Attendance.objects.filter(
            employee=employee,
            date__range=[start_date, end_date]
        )
        
        total_days = (end_date - start_date).days + 1
        present_days = attendance_records.filter(status='present').count()
        absent_days = attendance_records.filter(status='absent').count()
        leave_days = attendance_records.filter(status='leave').count()
        late_days = attendance_records.filter(status='late').count()
        half_days = attendance_records.filter(status='half_day').count()
        
        if total_days > 0:
            attendance_percentage = (present_days / total_days) * 100
        else:
            attendance_percentage = 0
        
        writer.writerow([
            f"EMP{employee.id:04d}",
            employee.full_name,
            employee.dept.name,
            employee.role.name,
            total_days,
            present_days,
            absent_days,
            leave_days,
            late_days,
            half_days,
            f"{attendance_percentage:.2f}%"
        ])
    
    return response

@login_required
def employee_attendance_summary(request, pk):
    """Get attendance summary for a specific employee"""
    employee = get_object_or_404(Employee, pk=pk)
    
    # Get current month attendance
    today = date.today()
    start_of_month = today.replace(day=1)
    
    month_attendance = Attendance.objects.filter(
        employee=employee,
        date__gte=start_of_month,
        date__lte=today
    )
    
    # Calculate statistics
    total_days = (today - start_of_month).days + 1
    present_days = month_attendance.filter(status='present').count()
    absent_days = month_attendance.filter(status='absent').count()
    leave_days = month_attendance.filter(status='leave').count()
    late_days = month_attendance.filter(status='late').count()
    
    if total_days > 0:
        attendance_percentage = (present_days / total_days) * 100
    else:
        attendance_percentage = 0
    
    # Recent attendance
    recent_attendance = Attendance.objects.filter(
        employee=employee
    ).order_by('-date')[:10]
    
    context = {
        'employee': employee,
        'total_days': total_days,
        'present_days': present_days,
        'absent_days': absent_days,
        'leave_days': leave_days,
        'late_days': late_days,
        'attendance_percentage': round(attendance_percentage, 2),
        'recent_attendance': recent_attendance,
    }
    
    return render(request, 'attendance/employee_attendance_summary.html', context)

# ======================
# EMPLOYEE VIEWS (Updated with attendance)
# ======================

class EmployeeListView(LoginRequiredMixin, ListView):
    """List all employees with search and filter"""
    model = Employee
    template_name = 'employees/employee_list.html'
    context_object_name = 'employees'
    paginate_by = 10
    
    def get_queryset(self):
        queryset = Employee.objects.select_related('dept', 'role').all()
        
        # Search functionality
        search_query = self.request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(first_name__icontains=search_query) |
                Q(last_name__icontains=search_query) |
                Q(phone__icontains=search_query) |
                Q(dept__name__icontains=search_query) |
                Q(role__name__icontains=search_query)
            )
        
        # Filter by department
        dept_filter = self.request.GET.get('dept')
        if dept_filter:
            queryset = queryset.filter(dept_id=dept_filter)
        
        # Filter by role
        role_filter = self.request.GET.get('role')
        if role_filter:
            queryset = queryset.filter(role_id=role_filter)
        
        return queryset.order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Add filter options
        context['departments'] = Department.objects.all()
        context['roles'] = Role.objects.all()
        
        # Add summary statistics
        employees = self.get_queryset()
        context['total_employees'] = employees.count()
        context['total_salary'] = employees.aggregate(Sum('salary'))['salary__sum'] or 0
        context['total_bonus'] = employees.aggregate(Sum('bonus'))['bonus__sum'] or 0
        context['avg_salary'] = employees.aggregate(Avg('salary'))['salary__avg'] or 0
        
        return context
    
@login_required
def employee_detail(request, pk):
    employee = get_object_or_404(Employee.objects.select_related('dept', 'role'), pk=pk)
    
    # Calculate employment duration
    today = timezone.now().date()
    delta = today - employee.hire_date
    years = delta.days // 365
    months = (delta.days % 365) // 30
    employment_duration = f"{years} years, {months} months"
    
    # Get department average salary
    dept_avg_salary = Employee.objects.filter(
        dept=employee.dept
    ).aggregate(avg_salary=Avg('salary'))['avg_salary'] or 0
    
    context = {
        'employee': employee,
        'employment_duration': employment_duration,
        'dept_avg_salary': dept_avg_salary,
    }
    
    return render(request, 'employees/employee_detail.html', context)

@login_required
def employee_create(request):
    """Create new employee"""
    if request.method == 'POST':
        form = EmployeeForm(request.POST)
        if form.is_valid():
            employee = form.save()
            messages.success(request, f'Employee {employee.first_name} {employee.last_name} created successfully!')
            return redirect('employee_detail', pk=employee.pk)
    else:
        form = EmployeeForm()
    
    context = {
        'form': form,
        'departments': Department.objects.all(),
        'roles': Role.objects.all(),
    }
    
    return render(request, 'employees/employee_form.html', context)

@login_required
def employee_edit(request, pk):
    """Edit existing employee"""
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        form = EmployeeForm(request.POST, instance=employee)
        if form.is_valid():
            employee = form.save()
            messages.success(request, f'Employee {employee.first_name} {employee.last_name} updated successfully!')
            return redirect('employee_detail', pk=employee.pk)
    else:
        form = EmployeeForm(instance=employee)
    
    context = {
        'form': form,
        'employee': employee,
        'departments': Department.objects.all(),
        'roles': Role.objects.all(),
    }
    
    return render(request, 'employees/employee_form.html', context)

@login_required
def employee_delete(request, pk):
    """Delete employee"""
    employee = get_object_or_404(Employee, pk=pk)
    
    if request.method == 'POST':
        employee_name = f"{employee.first_name} {employee.last_name}"
        employee.delete()
        messages.success(request, f'Employee {employee_name} deleted successfully!')
        return redirect('employee_list')
    
    context = {
        'object': employee,
        'object_type': 'Employee',
        'object_name': f"{employee.first_name} {employee.last_name}",
        'cancel_url': 'employee_list',
    }
    
    return render(request, 'shared/delete_confirm.html', context)

@login_required
def employee_export(request):
    """Export employees to CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="employees.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'First Name', 'Last Name', 'Department', 'Role', 
                    'Salary', 'Bonus', 'Phone', 'Hire Date', 'Created At'])
    
    employees = Employee.objects.select_related('dept', 'role').all()
    for emp in employees:
        writer.writerow([
            f"EMP{emp.id:04d}",
            emp.first_name,
            emp.last_name,
            emp.dept.name,
            emp.role.name,
            emp.salary,
            emp.bonus,
            emp.phone,
            emp.hire_date.strftime('%Y-%m-%d'),
            emp.created_at.strftime('%Y-%m-%d %H:%M:%S')
        ])
    
    return response

# ======================
# DEPARTMENT VIEWS
# ======================

class DepartmentListView(LoginRequiredMixin, ListView):
    """List all departments"""
    model = Department
    template_name = 'departments/department_list.html'
    context_object_name = 'departments'

@login_required
def export_department_report(request):
    """Export detailed department report to CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="department_detailed_report_{}.csv"'.format(
        date.today().strftime('%Y%m%d')
    )
    
    writer = csv.writer(response)
    
    # Header
    writer.writerow(['DETAILED DEPARTMENT REPORT', 'Generated: {}'.format(date.today().strftime('%Y-%m-%d %H:%M:%S'))])
    writer.writerow([])
    
    # Get all departments
    departments = Department.objects.all().order_by('name')
    
    for dept in departments:
        # Department header
        writer.writerow([f'DEPARTMENT: {dept.name}', f'LOCATION: {dept.location}'])
        writer.writerow([])
        
        # Department summary
        employees = dept.employee_set.select_related('role').all()
        employee_count = employees.count()
        
        if employee_count > 0:
            stats = employees.aggregate(
                total_salary=Sum('salary'),
                avg_salary=Avg('salary'),
                min_salary=Min('salary'),
                max_salary=Max('salary'),
                total_bonus=Sum('bonus')
            )
        else:
            stats = {
                'total_salary': 0,
                'avg_salary': 0,
                'min_salary': 0,
                'max_salary': 0,
                'total_bonus': 0
            }
        
        writer.writerow(['Department Summary:', '', '', '', '', ''])
        writer.writerow([
            'Total Employees',
            'Total Salary',
            'Average Salary',
            'Minimum Salary',
            'Maximum Salary',
            'Total Bonus'
        ])
        writer.writerow([
            employee_count,
            stats['total_salary'] or 0,
            round(stats['avg_salary'] or 0, 2),
            stats['min_salary'] or 0,
            stats['max_salary'] or 0,
            stats['total_bonus'] or 0
        ])
        writer.writerow([])
        
        # Employee details table
        if employee_count > 0:
            writer.writerow(['Employee Details:', '', '', '', '', '', ''])
            writer.writerow([
                'Employee ID',
                'Name',
                'Role',
                'Salary',
                'Bonus',
                'Total Compensation',
                'Hire Date'
            ])
            
            for emp in employees.order_by('first_name', 'last_name'):
                writer.writerow([
                    f"EMP{emp.id:04d}",
                    f"{emp.first_name} {emp.last_name}",
                    emp.role.name,
                    emp.salary,
                    emp.bonus,
                    emp.salary + emp.bonus,
                    emp.hire_date.strftime('%Y-%m-%d')
                ])
        else:
            writer.writerow(['No employees in this department'])
        
        writer.writerow([])
        writer.writerow([])  # Empty line between departments
    
    # Overall summary
    writer.writerow(['OVERALL SUMMARY'])
    writer.writerow([])
    
    all_employees = Employee.objects.all()
    total_employees = all_employees.count()
    total_departments = departments.count()
    
    if total_employees > 0:
        overall_stats = all_employees.aggregate(
            total_salary=Sum('salary'),
            avg_salary=Avg('salary'),
            total_bonus=Sum('bonus')
        )
        
        # Department distribution
        writer.writerow(['Department Distribution:', '', '', '', ''])
        writer.writerow(['Department', 'Employees', 'Percentage', 'Total Salary', 'Avg Salary'])
        
        for dept in departments:
            dept_employees = dept.employee_set.count()
            percentage = (dept_employees / total_employees * 100) if total_employees > 0 else 0
            dept_salary = dept.employee_set.aggregate(Sum('salary'))['salary__sum'] or 0
            dept_avg = dept.employee_set.aggregate(Avg('salary'))['salary__avg'] or 0
            
            writer.writerow([
                dept.name,
                dept_employees,
                f"{percentage:.1f}%",
                dept_salary,
                round(dept_avg, 2)
            ])
        
        writer.writerow([])
        writer.writerow(['Overall Statistics:', '', '', '', ''])
        writer.writerow([
            'Total Departments',
            'Total Employees',
            'Total Salary',
            'Average Salary',
            'Total Bonus'
        ])
        writer.writerow([
            total_departments,
            total_employees,
            overall_stats['total_salary'] or 0,
            round(overall_stats['avg_salary'] or 0, 2),
            overall_stats['total_bonus'] or 0
        ])
    
    return response

@login_required
def department_detail(request, pk):

    department = get_object_or_404(Department, pk=pk)
    employees = department.employee_set.select_related('role').all()

    context = {
        'department': department,
        'employees': employees,
    }

    return render(request, 'departments/department_detail.html', context)

@login_required
def department_create(request):
    """Create new department"""
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            department = form.save()
            messages.success(request, f'Department {department.name} created successfully!')
            return redirect('department_list')
    else:
        form = DepartmentForm()
    
    return render(request, 'departments/department_form.html', {'form': form})

@login_required
def department_edit(request, pk):
    """Edit existing department"""
    department = get_object_or_404(Department, pk=pk)
    
    if request.method == 'POST':
        form = DepartmentForm(request.POST, instance=department)
        if form.is_valid():
            department = form.save()
            messages.success(request, f'Department {department.name} updated successfully!')
            return redirect('department_list')
    else:
        form = DepartmentForm(instance=department)
    
    return render(request, 'departments/department_form.html', {'form': form})

@login_required
def department_delete(request, pk):
    """Delete department"""
    department = get_object_or_404(Department, pk=pk)
    
    if request.method == 'POST':
        employee_count = department.employee_set.count()
        if employee_count > 0:
            messages.error(request, f'Cannot delete department {department.name} because it has {employee_count} employees. Please reassign them first.')
            return redirect('department_list')
        
        department_name = department.name
        department.delete()
        messages.success(request, f'Department {department_name} deleted successfully!')
        return redirect('department_list')
    
    employee_count = department.employee_set.count()
    
    context = {
        'object': department,
        'object_type': 'Department',
        'object_name': department.name,
        'employee_count': employee_count,
        'cancel_url': 'department_list',
    }
    
    return render(request, 'shared/delete_confirm.html', context)

# ======================
# ROLE VIEWS
# ======================

class RoleListView(LoginRequiredMixin, ListView):
    """List all roles"""
    model = Role
    template_name = 'roles/role_list.html'
    context_object_name = 'roles'

@login_required
def role_detail(request, pk):
    """View role details"""
    role = get_object_or_404(Role, pk=pk)
    employees = role.employee_set.select_related('dept').all()
    
    context = {
        'role': role,
        'employees': employees,
    }
    
    return render(request, 'roles/role_detail.html', context)

@login_required
def role_create(request):
    """Create new role"""
    if request.method == 'POST':
        form = RoleForm(request.POST)
        if form.is_valid():
            role = form.save()
            messages.success(request, f'Role {role.name} created successfully!')
            return redirect('role_list')
    else:
        form = RoleForm()
    
    return render(request, 'roles/role_form.html', {'form': form})

@login_required
def role_edit(request, pk):
    """Edit existing role"""
    role = get_object_or_404(Role, pk=pk)
    
    if request.method == 'POST':
        form = RoleForm(request.POST, instance=role)
        if form.is_valid():
            role = form.save()
            messages.success(request, f'Role {role.name} updated successfully!')
            return redirect('role_list')
    else:
        form = RoleForm(instance=role)
    
    return render(request, 'roles/role_form.html', {'form': form})

@login_required
def role_delete(request, pk):
    """Delete role"""
    role = get_object_or_404(Role, pk=pk)
    
    if request.method == 'POST':
        employee_count = role.employee_set.count()
        if employee_count > 0:
            messages.error(request, f'Cannot delete role {role.name} because it has {employee_count} employees. Please reassign them first.')
            return redirect('role_list')
        
        role_name = role.name
        role.delete()
        messages.success(request, f'Role {role_name} deleted successfully!')
        return redirect('role_list')
    
    employee_count = role.employee_set.count()
    
    context = {
        'object': role,
        'object_type': 'Role',
        'object_name': role.name,
        'employee_count': employee_count,
        'cancel_url': 'role_list',
    }
    
    return render(request, 'shared/delete_confirm.html', context)

# ======================
# ATTENDANCE VIEWS
# ======================

class AttendanceListView(LoginRequiredMixin, ListView):
    """List all attendance records"""
    model = Attendance
    template_name = 'attendance/attendance_list.html'
    context_object_name = 'attendances'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Attendance.objects.select_related('employee').all()
        
        # Date filters
        from_date = self.request.GET.get('from_date')
        to_date = self.request.GET.get('to_date')
        
        if from_date:
            queryset = queryset.filter(date__gte=from_date)
        if to_date:
            queryset = queryset.filter(date__lte=to_date)
        
        # Employee filter
        employee_id = self.request.GET.get('employee')
        if employee_id:
            queryset = queryset.filter(employee_id=employee_id)
        
        # Status filter
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        # Search
        search = self.request.GET.get('q')
        if search:
            queryset = queryset.filter(
                Q(employee__first_name__icontains=search) |
                Q(employee__last_name__icontains=search) |
                Q(remarks__icontains=search)
            )
        
        return queryset.order_by('-date', 'employee__first_name')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Add filter options
        context['all_employees'] = Employee.objects.all()
        context['status_choices'] = Attendance.ATTENDANCE_STATUS
        
        # Calculate summary statistics
        queryset = self.get_queryset()
        
        context['summary'] = {
            'present': queryset.filter(status='present').count(),
            'absent': queryset.filter(status='absent').count(),
            'late': queryset.filter(status='late').count(),
            'half_day': queryset.filter(status='half_day').count(),
            'leave': queryset.filter(status='leave').count(),
            'holiday': queryset.filter(status='holiday').count(),
        }
        
        return context

    @login_required
    def attendance_detail(request, pk):
        """View attendance details"""
        attendance = get_object_or_404(Attendance.objects.select_related('employee'), pk=pk)
        
        context = {
            'attendance': attendance,
        }
        
        return render(request, 'attendance/attendance_detail.html', context)

    @login_required
    def attendance_create(request):
        """Create new attendance record"""
        if request.method == 'POST':
            form = AttendanceForm(request.POST)
            if form.is_valid():
                attendance = form.save()
                messages.success(request, f'Attendance recorded for {attendance.employee.full_name} on {attendance.date}')
                return redirect('attendance_list')
        else:
            form = AttendanceForm()
        
        context = {
            'form': form,
            'employees': Employee.objects.all(),
        }
        
        return render(request, 'attendance/attendance_form.html', context)

    @login_required
    def attendance_edit(request, pk):
        """Edit existing attendance record"""
        attendance = get_object_or_404(Attendance, pk=pk)
        
        if request.method == 'POST':
            form = AttendanceForm(request.POST, instance=attendance)
            if form.is_valid():
                attendance = form.save()
                messages.success(request, f'Attendance updated for {attendance.employee.full_name} on {attendance.date}')
                return redirect('attendance_list')
        else:
            form = AttendanceForm(instance=attendance)
        
        context = {
            'form': form,
            'attendance': attendance,
            'employees': Employee.objects.all(),
        }
        
        return render(request, 'attendance/attendance_form.html', context)

    @login_required
    def attendance_delete(request, pk):
        """Delete attendance record"""
        attendance = get_object_or_404(Attendance, pk=pk)
        
        if request.method == 'POST':
            employee_name = attendance.employee.full_name
            date_str = attendance.date.strftime('%Y-%m-%d')
            attendance.delete()
            messages.success(request, f'Attendance for {employee_name} on {date_str} deleted successfully!')
            return redirect('attendance_list')
        
        context = {
            'object': attendance,
            'object_type': 'Attendance Record',
            'object_name': f"{attendance.employee.full_name} - {attendance.date}",
            'cancel_url': 'attendance_list',
        }
        
        return render(request, 'shared/delete_confirm.html', context)


        # ======================
        # ERROR HANDLERS
        # ======================

        def handler404(request, exception):
            """Custom 404 page"""
            return render(request, 'errors/404.html', status=404)

        def handler500(request):
            """Custom 500 page"""
            return render(request, 'errors/500.html', status=500)

        def handler403(request, exception):
            """Custom 403 page"""
            return render(request, 'errors/403.html', status=403)

        def handler400(request, exception):
            """Custom 400 page"""
            return render(request, 'errors/400.html', status=400)