
# Create your models here.
from django.db import models

class Stock(models.Model):
    symbol = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    change_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.symbol} - {self.price}"

class Holding(models.Model):
    stock = models.OneToOneField(Stock, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=0)
    avg_buy_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.stock.symbol}: {self.quantity} @ {self.avg_buy_price}"

class CashAccount(models.Model):
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=100000.00)

    def __str__(self):
        return f"Cash: {self.balance}"


class Trade(models.Model):
    BUY = "BUY"
    SELL = "SELL"

    TRADE_TYPES = [
        (BUY, "Buy"),
        (SELL, "Sell"),
    ]

    stock = models.ForeignKey(
        Stock,
        on_delete=models.CASCADE
    )

    trade_type = models.CharField(
        max_length=4,
        choices=TRADE_TYPES
    )

    quantity = models.PositiveIntegerField()

    # Price at which the transaction happened
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    # price × quantity
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return (
            f"{self.trade_type} "
            f"{self.stock.symbol} "
            f"x {self.quantity}"
        )