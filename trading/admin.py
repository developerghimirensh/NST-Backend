from django.contrib import admin
from .models import Stock, Holding, CashAccount

admin.site.register(Stock)
admin.site.register(Holding)
admin.site.register(CashAccount)