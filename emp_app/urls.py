# urls.py
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # ======================
    # AUTHENTICATION URLS
    # ======================
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', views.CustomLogoutView.as_view(), name='logout'),
    path('logout/confirm/', views.logout_confirm, name='logout_confirm'),
    
    # ======================
    # DASHBOARD URLS
    # ======================
    path('', views.dashboard, name='dashboard'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # ======================
    # EMPLOYEE URLS
    # ======================
    path('employees/', views.EmployeeListView.as_view(), name='employee_list'),
    path('employees/<int:pk>/', views.employee_detail, name='employee_detail'),
    path('employees/new/', views.employee_create, name='employee_create'),
    path('employees/create/', views.employee_create, name='employee_create'),
    path('employees/<int:pk>/edit/', views.employee_edit, name='employee_edit'),
    path('employees/<int:pk>/update/', views.employee_edit, name='employee_edit'),
    path('employees/<int:pk>/delete/', views.employee_delete, name='employee_delete'),
    path('employees/export/', views.employee_export, name='employee_export'),
    
    # ======================
    # ATTENDANCE URLS
    # ======================
    path('attendance/', views.AttendanceListView.as_view, name='attendance_list'),
    path('attendance/new/', views.attendance_create, name='attendance_create'),
    path('attendance/create/', views.attendance_create, name='attendance_create'),
    path('attendance/<int:pk>/', views.attendance_detail, name='attendance_detail'),
    path('attendance/<int:pk>/edit/', views.attendance_edit, name='attendance_edit'),
    path('attendance/<int:pk>/update/', views.attendance_edit, name='attendance_edit'),
    path('attendance/<int:pk>/delete/', views.attendance_delete, name='attendance_delete'),
    path('attendance/bulk/', views.bulk_attendance, name='bulk_attendance'),
    path('attendance/mark-today/', views.mark_today_attendance, name='mark_today_attendance'),
    path('attendance/report/', views.attendance_report, name='attendance_report'),
    path('attendance/report/export/', views.export_attendance_report, name='export_attendance_report'),
    path('employees/<int:pk>/attendance/', views.employee_attendance_summary, name='employee_attendance_summary'),
    
    # ======================
    # DEPARTMENT URLS
    # ======================
    path('departments/', views.DepartmentListView.as_view(), name='department_list'),
    path('departments/<int:pk>/', views.department_detail, name='department_detail'),
    path('departments/new/', views.department_create, name='department_create'),
    path('departments/create/', views.department_create, name='department_create'),
    path('departments/<int:pk>/edit/', views.department_edit, name='department_edit'),
    path('departments/<int:pk>/update/', views.department_edit, name='department_edit'),
    path('departments/<int:pk>/delete/', views.department_delete, name='department_delete'),
    
    # ======================
    # ROLE URLS
    # ======================
    path('roles/', views.RoleListView.as_view(), name='role_list'),
    path('roles/<int:pk>/', views.role_detail, name='role_detail'),
    path('roles/new/', views.role_create, name='role_create'),
    path('roles/create/', views.role_create, name='role_create'),
    path('roles/<int:pk>/edit/', views.role_edit, name='role_edit'),
    path('roles/<int:pk>/update/', views.role_edit, name='role_edit'),
    path('roles/<int:pk>/delete/', views.role_delete, name='role_delete'),
    
    # ======================
    # REPORT URLS
    # ======================
    path('reports/', views.reports, name='reports'),
    path('reports/employees/export/', views.export_employee_report, name='export_employee_report'),
    path('reports/departments/export/', views.export_department_report, name='export_department_report'),
   # path('reports/salary/export/', views.export_salary_report, name='export_salary_report'),
]

# # Error handlers
# handler404 = views.handler404
# handler500 = views.handler500
# handler403 = views.handler403
# handler400 = views.handler400