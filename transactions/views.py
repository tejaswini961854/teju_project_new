from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction 
from .models import Transaction
from wallet.models import Wallet
from users.models import CustomUser

class TransactionViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    def create(self, request):
        amount = float(request.data.get('amount', 0))
        receiver_id = request.data.get('receiver_id')

        if amount <= 0:
            return Response({"error": "Invalid amount"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            receiver = CustomUser.objects.get(id=receiver_id)
            sender_wallet = Wallet.objects.get(user=request.user)
            receiver_wallet = Wallet.objects.get(user=receiver)
        except (CustomUser.DoesNotExist, Wallet.DoesNotExist):
            return Response({"error": "User or Wallet not found"}, status=status.HTTP_404_NOT_FOUND)

        if sender_wallet.balance < amount:
            # Error Handling Requirement: Prevent negative balances
            return Response({"error": "Insufficient balance"}, status=status.HTTP_400_BAD_REQUEST)

        # Use database transaction to ensure both wallets update safely
        with transaction.atomic():
            # 1. Deduct from sender
            sender_wallet.balance -= amount
            sender_wallet.save()

            # 2. Add to receiver
            receiver_wallet.balance += amount
            receiver_wallet.save()

            # 3. Log the transaction
            Transaction.objects.create(
                sender=request.user,
                receiver=receiver,
                amount=amount,
                status='success'
            )

        return Response({"message": "Transfer successful"})
