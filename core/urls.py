from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import views

urlpatterns = [
    # Authentification
    path('api/register/', views.register, name='register'),
    path('api/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Utilisateur connecté
    path('api/me/', views.get_current_user, name='me'),  # <-- AJOUT

    # Demandes
    path('api/requests/', views.request_list_create, name='requests'),
    path('api/requests/<int:pk>/', views.request_detail, name='request_detail'),

    # Avis
    path('api/requests/<int:pk>/review/', views.create_review, name='create_review'),

    # Dashboard Admin
    path('api/dashboard/', views.dashboard_stats, name='dashboard'),
]