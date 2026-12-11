from django.urls import path

from . import views

urlpatterns = [
    path('', views.tmz_balances, name='tmz_registry'),
    path('registry/', views.tmz_balances, name='tmz_registry_alias'),
    path('nomenclature/', views.tmz_nomenclature, name='tmz_nomenclature'),
    path('nomenclature/save/', views.tmz_nomenclature_save, name='tmz_nomenclature_save'),
    path('balances/', views.tmz_balances, name='tmz_balances'),
    path('opening/', views.tmz_opening_create, name='tmz_opening'),
    path('receipts/', views.tmz_receipts, name='tmz_receipts'),
    path('receipts/new/', views.tmz_receipt_create, name='tmz_receipt_create'),
    path('receipts/confirm-activity/', views.tmz_receipt_confirm_activity, name='tmz_receipt_confirm_activity'),
    path('issues/', views.tmz_issues, name='tmz_issues'),
    path('issues/new/', views.tmz_issue_create, name='tmz_issue_create'),
    path('warehouses/', views.tmz_warehouses, name='tmz_warehouses'),
    path('warehouses/save/', views.tmz_warehouse_save, name='tmz_warehouse_save'),
    path('transfers/new/', views.tmz_transfer_create, name='tmz_transfer_create'),
    path('stocktakes/', views.tmz_stocktakes, name='tmz_stocktakes'),
    path('stocktakes/new/', views.tmz_stocktake_create, name='tmz_stocktake_create'),
    path('movements/', views.tmz_movements, name='tmz_movements'),
    path('inventory-check/', views.tmz_stocktakes, name='tmz_inventory'),
    path('excel/template/<str:kind>/', views.tmz_excel_template, name='tmz_excel_template'),
    path('excel/export/<str:kind>/', views.tmz_excel_export, name='tmz_excel_export'),
    path('excel/import/<str:kind>/', views.tmz_excel_import, name='tmz_excel_import'),
    path('pdf/transfer/<int:pk>/', views.tmz_pdf_transfer, name='tmz_pdf_transfer'),
    path('pdf/issue/<int:pk>/', views.tmz_pdf_issue, name='tmz_pdf_issue'),
    path('pdf/stocktake/<int:pk>/', views.tmz_pdf_stocktake, name='tmz_pdf_stocktake'),
    path('period-lock/', views.tmz_period_lock, name='tmz_period_lock'),
]
