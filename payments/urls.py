from django.urls import path

from . import views

urlpatterns = [
    path('', views.recon_home, name='recon_home'),
    path('debts/', views.recon_debts, name='recon_debts'),
    path('debts/counterparty/<int:pk>/', views.recon_cp_detail, name='recon_cp_detail'),
    path('debts/tax/<int:pk>/', views.recon_tax_detail, name='recon_tax_detail'),
    path('debts/tax/doc/<int:pk>/', views.recon_tax_doc, name='recon_tax_doc'),
    path('debts/act/<str:kind>/<int:pk>.pdf', views.recon_act_pdf, name='recon_act_pdf'),
    path('debts/opening/template/', views.recon_opening_template, name='recon_opening_template'),
    path('debts/opening/import/', views.recon_opening_import, name='recon_opening_import'),
    path('debts/opening/save/', views.recon_opening_save, name='recon_opening_save'),
    path('debts/bank/template/', views.recon_bank_template, name='recon_bank_template'),
    path('debts/bank/upload/', views.recon_bank_upload, name='recon_bank_upload'),
    path('counterparties/', views.recon_parties, name='recon_parties'),
    path('counterparties/add/', views.recon_party_add, name='recon_party_add'),
    path('counterparties/<int:pk>/edit/', views.recon_party_edit, name='recon_party_edit'),
    path('counterparties/template/', views.recon_party_template, name='recon_party_template'),
    path('counterparties/import/', views.recon_party_import, name='recon_party_import'),
    path('counterparties/<int:pk>/contracts/', views.recon_contracts, name='recon_party_contracts'),
    path('contracts/', views.recon_contracts, name='recon_contracts'),
    path('contracts/add/', views.recon_contract_add, name='recon_contract_add'),
    path('tax-payments/', views.recon_old),
    path('tax-payments/create/', views.recon_old),
    path('reconciliation/tax/', views.recon_old),
    path('reconciliation/counterparties/', views.recon_old),
]
