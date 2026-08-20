from django.contrib import admin
from .models import Stock, Profile, Holding, Transaction, WatchlistItem

admin.site.register(Stock)
admin.site.register(Profile)
admin.site.register(Holding)
admin.site.register(Transaction)
admin.site.register(WatchlistItem)