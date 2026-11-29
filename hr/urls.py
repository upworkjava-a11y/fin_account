from django.urls import path

from . import employee_views, views, wizard_views

urlpatterns = [
    path('', views.personnel_card, name='hr_employees'),
    path('employees/', views.personnel_card, name='hr_employees_alias'),
    path('departments/new/', views.department_form, name='hr_department_new'),
    path('departments/<int:pk>/edit/', views.department_form, name='hr_department_edit'),
    path('workplaces/new/', views.workplace_create, name='hr_workplace_new'),
    path('workplaces/<int:workplace_id>/edit/', views.workplace_edit, name='hr_workplace_edit'),
    path('workplaces/<int:workplace_id>/', views.workplace_detail, name='hr_workplace_detail'),
    path('workplaces/<int:workplace_id>/delete/', views.workplace_delete, name='hr_workplace_delete'),
    path('hire/<int:workplace_id>/', views.hire_start, name='hr_hire'),
    path('hire/<int:workplace_id>/contract/', views.hire_contract, name='hr_hire_contract'),
    path('hire/<int:workplace_id>/lookup/', views.hire_lookup, name='hr_hire_lookup'),
    path('hire/<int:workplace_id>/discard/', views.hire_discard, name='hr_hire_discard'),
    path('hire/<int:workplace_id>/e-form/', wizard_views.hire_eform, name='hr_hire_eform'),
    path('hire/<int:workplace_id>/e-contract/preview/', wizard_views.econtract_preview, name='hr_econtract_preview'),
    path('hire/<int:workplace_id>/e-contract/pdf/', wizard_views.econtract_pdf, name='hr_econtract_pdf'),
    path('hire/<int:workplace_id>/e-contract/<int:step>/', wizard_views.econtract_step, name='hr_econtract_step'),
    path('employee/<int:employee_id>/', employee_views.employee_card, name='hr_employee_card'),
    path('archive/', employee_views.employee_archive, name='hr_archive'),
    path('documents/<int:doc_id>/', employee_views.document_view, name='hr_document_view'),
    path('documents/<int:doc_id>/download/', employee_views.document_download, name='hr_document_download'),
    path('documents/<int:doc_id>/delete/', employee_views.document_delete, name='hr_document_delete'),
    path('documents/<int:doc_id>/sign/', employee_views.document_sign, name='hr_document_sign'),
    path('verify/<uuid:token>/', employee_views.document_verify, name='hr_doc_verify'),
    path('payroll/', views.payroll, name='hr_payroll'),
    path('pit-social/', views.pit_social, name='hr_pit_social'),
    path('orders/', views.orders_archive, name='hr_orders'),
]
