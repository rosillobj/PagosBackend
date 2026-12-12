from ipaddress import IPv4Address
from django.db import transaction, IntegrityError
from rest_framework import serializers
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Cliente, Pagos
from .serializers import ClienteSerializer
from .ip_inventory import RESERVED_OCTETS


def client_ip_parts(value):
    address = IPv4Address(value.strip())
    parts = tuple(map(int, str(address).split(".")))
    if parts[:2] != (192, 168) or not 1 <= parts[2] <= 19 or not 1 <= parts[3] <= 253:
        raise ValueError("Usa una IP entre 192.168.1.1 y 192.168.19.253, con host entre 1 y 253.")
    if parts[2] == 1 and parts[3] in RESERVED_OCTETS | {1, 2}:
        raise ValueError("Esta IP está reservada para infraestructura.")
    return str(address), parts[2], parts[3]


class NewClientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = ("nombre", "direccion", "telefono", "ip_completa", "Tipo_instalacion", "frecuencia_pago")
        extra_kwargs = {
            "Tipo_instalacion": {"required": True, "allow_null": False, "allow_blank": False},
            "frecuencia_pago": {"required": True},
        }

    def validate_ip_completa(self, value):
        try:
            return client_ip_parts(value)[0]
        except ValueError as exc:
            raise serializers.ValidationError(str(exc))

    def create(self, validated_data):
        ip, first, second = client_ip_parts(validated_data["ip_completa"])
        return Cliente.objects.create(**validated_data, primera_parte_ip=first, segunda_parte_ip=second, cortado=False)


class CreateClientView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.pk != 1:
            return Response({"detail": "Solo el usuario 1 puede agregar clientes."}, status=403)
        serializer = NewClientSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                client = serializer.save()
                Pagos.objects.create(id_cliente=client, id_user=request.user)
        except IntegrityError:
            return Response({"detail": "Ya existe un cliente con ese nombre o IP. Actualiza la lista antes de reintentar."}, status=409)
        return Response(ClienteSerializer(client).data, status=201)
