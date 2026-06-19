from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import User, ServiceRequest, Payment, Review

# --- Serializer pour l'utilisateur (récupération du profil) ---
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'username', 'role', 'phone', 'address')

# --- Serializer pour l'inscription ---
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ('email', 'username', 'password', 'password2', 'role', 'phone', 'address')

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Les mots de passe ne correspondent pas."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create(
            email=validated_data['email'],
            username=validated_data['username'],
            role=validated_data.get('role', 'client'),
            phone=validated_data.get('phone', ''),
            address=validated_data.get('address', '')
        )
        user.set_password(validated_data['password'])
        user.save()
        return user

# --- Serializer pour afficher une demande ---
class ServiceRequestSerializer(serializers.ModelSerializer):
    client_email = serializers.EmailField(source='client.email', read_only=True)
    provider_email = serializers.EmailField(source='provider.email', read_only=True, allow_null=True)

    class Meta:
        model = ServiceRequest
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'client')

# --- Serializer pour les avis ---
class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'request')