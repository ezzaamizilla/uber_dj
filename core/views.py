from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.views import TokenObtainPairView
from django.shortcuts import get_object_or_404
from django.db import models  # <-- pour la somme dans dashboard
from datetime import datetime

from .models import User, ServiceRequest, Payment, Review
from .serializers import RegisterSerializer, ServiceRequestSerializer, ReviewSerializer, UserSerializer

# 1. Vue pour l'inscription
@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        return Response({"message": "Utilisateur créé avec succès !"}, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# 2. Récupérer l'utilisateur connecté (pour le frontend)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_current_user(request):
    serializer = UserSerializer(request.user)
    return Response(serializer.data)

# 3. Vue pour les demandes de service (GET/POST)
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def request_list_create(request):
    user = request.user

    if request.method == 'GET':
        # ... (inchangé)
        pass

    elif request.method == 'POST':
        if user.role != 'client':
            return Response({"error": "Seul un client peut créer une demande."}, status=status.HTTP_403_FORBIDDEN)

        # On ne modifie pas le data, on garde les champs envoyés par Flutter
        serializer = ServiceRequestSerializer(data=request.data)
        if serializer.is_valid():
            # On assigne le client lors de la sauvegarde
            service = serializer.save(client=user)
            # Créer le paiement associé
            Payment.objects.create(request=service, amount=service.total_price, is_paid=False)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# 4. Détail d'une demande (et actions spécifiques)
@api_view(['GET', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def request_detail(request, pk):
    service = get_object_or_404(ServiceRequest, id=pk)
    user = request.user

    # Permission : seul le client, le provider assigné, ou l'admin peut voir/modifier
    if user.role != 'admin' and service.client != user and service.provider != user:
        return Response({"error": "Vous n'êtes pas autorisé."}, status=status.HTTP_403_FORBIDDEN)

    if request.method == 'GET':
        serializer = ServiceRequestSerializer(service)
        return Response(serializer.data)

    elif request.method == 'PATCH':
        action_type = request.data.get('action')

        # --- Action : Fournisseur accepte la demande ---
        if action_type == 'accept':
            print(f"🔵 Avant accept : status={service.status}, provider={service.provider}")  # log
            if service.status != 'pending':
                return Response({"error": "Cette demande n'est plus disponible."}, status=status.HTTP_400_BAD_REQUEST)
            if user.role != 'provider':
                return Response({"error": "Seul un fournisseur peut accepter."}, status=status.HTTP_403_FORBIDDEN)
            service.provider = user
            service.status = 'accepted'
            service.save()
            print(f"🟢 Après accept : status={service.status}, provider={service.provider}")  # log
            return Response({"message": "Demande acceptée !"})

        # --- Action : Fournisseur déclare la réalisation ---
        elif action_type == 'complete':
            if service.provider != user:
                return Response({"error": "Vous n'êtes pas le prestataire."}, status=status.HTTP_403_FORBIDDEN)
            if service.status != 'accepted':
                return Response({"error": "La demande doit être acceptée avant d'être complétée."}, status=status.HTTP_400_BAD_REQUEST)
            service.status = 'completed'
            service.save()
            return Response({"message": "Service déclaré terminé ! En attente de confirmation client."})

        # --- Action : Client confirme la réalisation (statut 'confirmed') ---
        elif action_type == 'confirm':
            if service.client != user:
                return Response({"error": "Vous n'êtes pas le client."}, status=status.HTTP_403_FORBIDDEN)
            if service.status != 'completed':
                return Response({"error": "Le fournisseur doit d'abord terminer le service."}, status=status.HTTP_400_BAD_REQUEST)
            service.status = 'confirmed'  # Maintenant ce statut existe dans le modèle
            service.save()
            return Response({"message": "Service confirmé par le client !"})

        # --- Action : Paiement simulé ---
        elif action_type == 'pay':
            if service.client != user:
                return Response({"error": "Vous n'êtes pas le client."}, status=status.HTTP_403_FORBIDDEN)
            payment = Payment.objects.get(request=service)
            if payment.is_paid:
                return Response({"message": "Déjà payé."}, status=status.HTTP_200_OK)
            payment.is_paid = True
            payment.paid_at = datetime.now()
            payment.save()
            return Response({"message": "Paiement simulé effectué avec succès !"})

        else:
            return Response({"error": "Action non reconnue. Utilisez 'accept', 'complete', 'confirm' ou 'pay'."}, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        if user.role != 'admin':
            return Response({"error": "Seul l'admin peut supprimer."}, status=status.HTTP_403_FORBIDDEN)
        service.delete()
        return Response({"message": "Demande supprimée."})

# 5. Déposer un avis
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_review(request, pk):
    service = get_object_or_404(ServiceRequest, id=pk)
    if service.client != request.user:
        return Response({"error": "Seul le client peut noter."}, status=status.HTTP_403_FORBIDDEN)

    if Review.objects.filter(request=service).exists():
        return Response({"error": "Vous avez déjà noté cette demande."}, status=status.HTTP_400_BAD_REQUEST)

    data = request.data.copy()
    data['request'] = service.id
    serializer = ReviewSerializer(data=data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# 6. Tableau de bord Admin
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_stats(request):
    if request.user.role != 'admin':
        return Response({"error": "Accès réservé à l'admin."}, status=status.HTTP_403_FORBIDDEN)

    total_requests = ServiceRequest.objects.count()
    total_clients = User.objects.filter(role='client').count()
    total_providers = User.objects.filter(role='provider').count()
    completed_requests = ServiceRequest.objects.filter(status='completed').count()
    total_revenue = Payment.objects.filter(is_paid=True).aggregate(sum=models.Sum('amount'))['sum'] or 0

    return Response({
        'total_requests': total_requests,
        'total_clients': total_clients,
        'total_providers': total_providers,
        'completed_requests': completed_requests,
        'total_revenue': total_revenue,
    })