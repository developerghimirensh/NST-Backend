from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.authtoken.models import Token
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
import requests
from decimal import Decimal
from .models import Stock, Profile, Holding, Transaction, WatchlistItem


# ---------- AUTH ----------

@api_view(['POST'])
def register(request):
    username = request.data.get('username')
    password = request.data.get('password')
    email = request.data.get('email', '')

    if not username or not password:
        return Response({'error': 'Username and password are required'}, status=400)

    if User.objects.filter(username=username).exists():
        return Response({'error': 'Username already taken'}, status=400)

    user = User.objects.create_user(username=username, password=password, email=email)
    Profile.objects.create(user=user)
    token = Token.objects.create(user=user)

    return Response({'token': token.key, 'username': user.username})


@api_view(['POST'])
def login(request):
    username = request.data.get('username')
    password = request.data.get('password')

    user = authenticate(username=username, password=password)

    if user is None:
        return Response({'error': 'Invalid username or password'}, status=400)

    token, created = Token.objects.get_or_create(user=user)
    Profile.objects.get_or_create(user=user)

    return Response({'token': token.key, 'username': user.username})


# ---------- LIVE NEPSE DATA ----------

@api_view(['GET'])
def nepse_data(request):
    search = request.GET.get('search', '').lower()
    page = int(request.GET.get('page', 1))
    limit = int(request.GET.get('limit', 50))

    res = requests.get('https://shubhamnpk.github.io/yonepse/data/market/live.json')
    raw = res.json()

    stocks = raw.get('data', raw) if isinstance(raw, dict) else raw

    results = []
    for s in stocks:
        symbol = s.get('symbol', '')
        name = s.get('name', '')
        if search and search not in symbol.lower() and search not in name.lower():
            continue
        results.append({
            'symbol': symbol,
            'name': name,
            'price': s.get('ltp', 0),
            'changePercent': s.get('percent_change', 0),
        })

    start = (page - 1) * limit
    end = start + limit
    return Response(results[start:end])


# ---------- PORTFOLIO (per user) ----------

@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def portfolio_summary(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    holdings = Holding.objects.filter(user=request.user, quantity__gt=0)

    data = {
        'cash': float(profile.cash_balance),
        'holdings': [
            {
                'symbol': h.symbol,
                'quantity': h.quantity,
                'avgBuyPrice': float(h.avg_buy_price),
            }
            for h in holdings
        ]
    }
    return Response(data)


# ---------- BUY / SELL ----------

@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def buy_stock(request):
    symbol = request.data.get('symbol')
    quantity = int(request.data.get('quantity', 0))
    price = Decimal(str(request.data.get('price', 0)))

    if not symbol or quantity <= 0 or price <= 0:
        return Response({'error': 'Invalid trade details'}, status=400)

    profile, _ = Profile.objects.get_or_create(user=request.user)
    total_cost = price * quantity

    if total_cost > profile.cash_balance:
        return Response({'error': 'Not enough cash balance'}, status=400)

    profile.cash_balance -= total_cost
    profile.save()

    holding, created = Holding.objects.get_or_create(user=request.user, symbol=symbol)
    new_quantity = holding.quantity + quantity
    new_avg = ((holding.avg_buy_price * holding.quantity) + total_cost) / new_quantity
    holding.quantity = new_quantity
    holding.avg_buy_price = new_avg
    holding.save()

    Transaction.objects.create(
        user=request.user, symbol=symbol, action=Transaction.BUY,
        quantity=quantity, price=price
    )

    return Response({'message': f'Bought {quantity} shares of {symbol}'})



@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def sell_stock(request):
    symbol = request.data.get('symbol')
    quantity = int(request.data.get('quantity', 0))
    price = Decimal(str(request.data.get('price', 0)))

    try:
        holding = Holding.objects.get(user=request.user, symbol=symbol)
    except Holding.DoesNotExist:
        return Response({'error': 'You do not own this stock'}, status=400)

    if quantity > holding.quantity:
        return Response({'error': 'Not enough shares to sell'}, status=400)

    holding.quantity -= quantity
    holding.save()

    profile, _ = Profile.objects.get_or_create(user=request.user)
    profile.cash_balance += price * quantity
    profile.save()

    Transaction.objects.create(
        user=request.user, symbol=symbol, action=Transaction.SELL,
        quantity=quantity, price=price
    )

    return Response({'message': f'Sold {quantity} shares of {symbol}'})

# ---------- TRANSACTION HISTORY ----------

@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def transaction_history(request):
    transactions = Transaction.objects.filter(user=request.user).order_by('-timestamp')
    data = [
        {
            'symbol': t.symbol,
            'action': t.action,
            'quantity': t.quantity,
            'price': float(t.price),
            'timestamp': t.timestamp.isoformat(),
        }
        for t in transactions
    ]
    return Response(data)


# ---------- WATCHLIST (per user) ----------

@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def get_watchlist(request):
    items = WatchlistItem.objects.filter(user=request.user)
    return Response([{'symbol': i.symbol, 'name': i.name} for i in items])


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def add_watchlist(request):
    symbol = request.data.get('symbol')
    name = request.data.get('name', '')
    WatchlistItem.objects.get_or_create(user=request.user, symbol=symbol, defaults={'name': name})
    return Response({'message': f'Added {symbol} to watchlist'})


@api_view(['DELETE'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def remove_watchlist(request, symbol):
    WatchlistItem.objects.filter(user=request.user, symbol=symbol).delete()
    return Response({'message': f'Removed {symbol} from watchlist'})