from ipaddress import IPv4Address
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Cliente
from .antenna_credentials import query_with_credentials
from .sector_reboot_mikrotik import SECTORS, send_router_reboot


def valid_client_ip(ip):
    try:
        address = IPv4Address(ip)
    except ValueError:
        return False
    excluded = {f"192.168.1.{value}" for value in (*SECTORS, 2, 179, 254)}
    return (address.is_private and not address.is_loopback and not address.is_link_local
            and not address.is_multicast and not address.is_unspecified and str(address) not in excluded)


class RebootMikrotikClient(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if request.user.pk != 1:
            return Response({"detail": "Solo el usuario 1 puede reiniciar antenas."}, status=403)
        client = get_object_or_404(Cliente, pk=pk)
        if (client.Tipo_instalacion or "").strip().lower() != "mikrotik":
            return Response({"detail": "El cliente no tiene una antena MikroTik."}, status=400)
        ip = (client.ip_completa or "").strip()
        if not valid_client_ip(ip):
            return Response({"detail": "La IP no es válida para una antena cliente o corresponde a infraestructura."}, status=400)
        if request.data.get("confirm_ip") != ip:
            return Response({"detail": "La IP del cliente cambió. Actualiza la pantalla antes de reiniciar."}, status=409)
        result = query_with_credentials(send_router_reboot, ip, ("admin", "ubnt2"), "mikrotik")
        return Response({"cliente_id": client.pk, "ip": ip, "reboot": result})
