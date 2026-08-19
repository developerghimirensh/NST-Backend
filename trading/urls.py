from django.urls import path
from . import views


urlpatterns = [
    path('stocks/', views.stock_list, name='stock-list'),
    path('buy/', views.buy_stock, name='buy-stock'),
    path('sell/', views.sell_stock, name='sell-stock'),
    path('portfolio/', views.portfolio_summary, name='portfolio-summary'),

    # Separate NEPSE data API
    path('nepse/', views.nepse_data, name='nepse-data'),
]