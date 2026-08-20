from django.urls import path
from . import views

urlpatterns = [
    path('auth/register/', views.register, name='register'),
    path('auth/login/', views.login, name='login'),

    path('nepse/', views.nepse_data, name='nepse-data'),

    path('portfolio/', views.portfolio_summary, name='portfolio-summary'),
    path('buy/', views.buy_stock, name='buy-stock'),
    path('sell/', views.sell_stock, name='sell-stock'),
    path('transactions/', views.transaction_history, name='transaction-history'),

    path('watchlist/', views.get_watchlist, name='watchlist-get'),
    path('watchlist/add/', views.add_watchlist, name='watchlist-add'),
    path('watchlist/remove/<str:symbol>/', views.remove_watchlist, name='watchlist-remove'),
]