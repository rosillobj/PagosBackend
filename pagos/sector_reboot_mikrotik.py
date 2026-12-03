import logging
from librouteros import connect
from librouteros.exceptions import LibRouterosError
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .antenna_credentials import query_with_credentials

SECTORS = frozenset((101, 120, 128))


def reboot_router(ip, username, password):
    if ip not in {f"192.168.1.{sector}" for sector in SECTORS}:
        return {"ok": False, "stage": "validation", "message": "Destino de reinicio no permitido."}
    return send_router_reboot(ip, username, password)


def send_router_reboot(ip, username, password):
    api = None
    command_started = False
    try:
        api = connect(host=ip, username=username, password=password, timeout=5)
        # Read first: credential retries must happen only before sending the command.
        list(api("/system/identity/print"))
        command_started = True
        list(api("/system/reboot"))
        return {"ok": True, "message": "El MikroTik aceptó el comando de reinicio."}
    except Exception as exc:
        if command_started:
            return {"ok": False, "stage": "unconfirmed", "message": "La conexión se cerró o no confirmó el comando. El equipo podría estar reiniciándose; espera a que vuelva antes de reintentar."}
        if isinstance(exc, LibRouterosError):
            return {"ok": False, "stage": "api_error", "message": str(exc)}
        return {"ok": False, "stage": "connection", "message": "No se pudo conectar a la API del equipo."}
    finally:
        if api is not None:
            try:
                api.close()
            except Exception:
                pass


class RebootMikrotikSector(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if request.user.pk != 1:
            return Response({"detail": "Solo el usuario 1 puede reiniciar sectores."}, status=403)
        if pk not in SECTORS:
            return Response({"detail": "Sector no permitido. El router 192.168.1.2 está excluido."}, status=400)
        ip = f"192.168.1.{pk}"
        if request.data.get("confirm_ip") != ip:
            return Response({"detail": "La IP confirmada no corresponde al sector."}, status=400)
        result = query_with_credentials(reboot_router, ip, ("admin", "ubnt2"), "mikrotik")
        return Response({"ip": ip, "reboot": result})
