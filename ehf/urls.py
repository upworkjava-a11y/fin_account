from django.urls import path

from . import views

urlpatterns = [
    path('', views.incoming, name='ehf_incoming'),
    path('incoming/', views.incoming, name='ehf_incoming_alias'),
    path('outgoing/', views.outgoing, name='ehf_outgoing'),
    path('drafts/', views.drafts, name='ehf_drafts'),
    path('templates/', views.templates_page, name='ehf_templates'),
    path('excel/', views.excel_page, name='ehf_excel'),
    path('excel/template/<slug:key>/', views.excel_template, name='ehf_excel_template'),
    path('excel/guide/<slug:key>/', views.excel_guide, name='ehf_excel_guide'),
    path('excel/file/<int:pk>/', views.excel_file, name='ehf_excel_file'),
    path('new/', views.create, name='ehf_create'),
    path('<int:pk>/edit/', views.edit, name='ehf_edit'),
    path('balance/', views.balance, name='ehf_balance'),
]
