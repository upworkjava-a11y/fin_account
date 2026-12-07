from django.contrib import admin

from .models import Counterparty, Document, ExcelUpload, LedgerEntry, SavedCard

admin.site.register(Document)
admin.site.register(Counterparty)
admin.site.register(ExcelUpload)
admin.site.register(LedgerEntry)
admin.site.register(SavedCard)
