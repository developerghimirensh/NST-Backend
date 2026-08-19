from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Stock

@api_view(['GET'])
def stock_list(request):
    stocks = Stock.objects.all()
    data = []
    for stock in stocks:
        data.append({
            'id': stock.id,
            'symbol': stock.symbol,
            'name': stock.name,
            'price': float(stock.price),
            'changePercent': float(stock.change_percent),
        })
    return Response(data)


from .models import Stock, Holding, CashAccount

@api_view(['POST'])
def buy_stock(request):
    symbol = request.data.get('symbol')
    quantity = int(request.data.get('quantity', 0))

    try:
        stock = Stock.objects.get(symbol=symbol)
    except Stock.DoesNotExist:
        return Response({'error': 'Stock not found'}, status=404)

    cash_account = CashAccount.objects.first()
    total_cost = stock.price * quantity

    if total_cost > cash_account.balance:
        return Response({'error': 'Not enough cash balance'}, status=400)

    cash_account.balance -= total_cost
    cash_account.save()

    holding, created = Holding.objects.get_or_create(stock=stock)
    new_quantity = holding.quantity + quantity
    new_avg = ((holding.avg_buy_price * holding.quantity) + total_cost) / new_quantity
    holding.quantity = new_quantity
    holding.avg_buy_price = new_avg
    holding.save()

    return Response({'message': f'Bought {quantity} shares of {stock.symbol}'})


@api_view(['POST'])
def sell_stock(request):
    symbol = request.data.get('symbol')
    quantity = int(request.data.get('quantity', 0))

    try:
        stock = Stock.objects.get(symbol=symbol)
        holding = Holding.objects.get(stock=stock)
    except (Stock.DoesNotExist, Holding.DoesNotExist):
        return Response({'error': 'You do not own this stock'}, status=400)

    if quantity > holding.quantity:
        return Response({'error': 'Not enough shares to sell'}, status=400)

    holding.quantity -= quantity
    holding.save()

    cash_account = CashAccount.objects.first()
    cash_account.balance += stock.price * quantity
    cash_account.save()

    return Response({'message': f'Sold {quantity} shares of {stock.symbol}'})


@api_view(['GET'])
def portfolio_summary(request):
    cash_account = CashAccount.objects.first()
    holdings = Holding.objects.filter(quantity__gt=0)

    data = {
        'cash': float(cash_account.balance),
        'holdings': [
            {
                'symbol': h.stock.symbol,
                'quantity': h.quantity,
                'avgBuyPrice': float(h.avg_buy_price),
            }
            for h in holdings
        ]
    }
    return Response(data)



import requests

@api_view(['GET'])
def nepse_data(request):
    url = "https://shubhamnpk.github.io/yonepse/data/market/live.json"
    try:
        response = requests.get(url, timeout=10)
    except requests.RequestException:
        return Response({"error": "Failed to connect to NEPSE data source"}, status=500)

    if response.status_code != 200:
        return Response({"error": "Failed to fetch NEPSE data"}, status=500)

    stocks = response.json()

    search = request.GET.get("search", "").strip().lower()
    if search:
        stocks = [
            stock for stock in stocks
            if stock.get("symbol", "").lower().startswith(search)
            or stock.get("name", "").lower().startswith(search)
        ]

    try:
        page = int(request.GET.get("page", 1))
        limit = int(request.GET.get("limit", 20))
    except ValueError:
        return Response({"error": "page and limit must be numbers"}, status=400)

    page = max(page, 1)
    limit = max(limit, 1)
    start = (page - 1) * limit
    end = start + limit

    return Response({
        "count": len(stocks),
        "page": page,
        "limit": limit,
        "results": stocks[start:end],
    })