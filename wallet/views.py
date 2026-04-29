from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.db.models import Sum
from datetime import datetime

from .models import Wallet
from expenses.models import Expense

class WalletViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    # Rule: Users can only see their own data
    def list(self, request):
        wallet, created = Wallet.objects.get_or_create(user=request.user)
        return Response({"balance": wallet.balance, "currency": wallet.currency})

    @action(detail=False, methods=['post'])
    def add_money(self, request):
        amount = float(request.data.get('amount', 0))
        if amount <= 0:
            return Response({"error": "Invalid input"}, status=status.HTTP_400_BAD_REQUEST)
        
        # FIX: Create the wallet if it doesn't exist yet!
        wallet, created = Wallet.objects.get_or_create(user=request.user)
        
        wallet.balance += amount
        wallet.save()
        return Response({"message": "Money added", "new_balance": wallet.balance})

    @action(detail=False, methods=['post'])
    def withdraw_money(self, request):
        amount = float(request.data.get('amount', 0))
        
        # FIX: Create the wallet if it doesn't exist yet!
        wallet, created = Wallet.objects.get_or_create(user=request.user)
        
        # Rule: Balance should never go negative
        if wallet.balance < amount:
            return Response({"error": "Insufficient balance"}, status=status.HTTP_400_BAD_REQUEST)
            
        wallet.balance -= amount
        wallet.save()
        return Response({"message": "Withdrawal successful", "new_balance": wallet.balance})


class AnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        
        # Proactive FIX: Create the wallet if they hit analytics first
        wallet, created = Wallet.objects.get_or_create(user=user)
        current_month = datetime.now().month

        # Calculate total expenses this month
        monthly_expenses = Expense.objects.filter(
            user=user, date__month=current_month
        ).aggregate(Sum('amount'))['amount__sum'] or 0

        # Group expenses by category
        category_expenses = Expense.objects.filter(user=user).values('category').annotate(total=Sum('amount'))

        return Response({
            "balance_summary": {
                "current_balance": wallet.balance,
                "currency": wallet.currency
            },
            "total_expenses_this_month": monthly_expenses,
            "expenses_by_category": category_expenses
        })