"""One read-only queue snapshot, included in antenna status polling."""
import os
import time
import logging
from librouteros import connect
from .traffic_metrics import counters, select_queue


def live_traffic_snapshot(ip):
    api = None
    try:
        password = os.environ.get("MIKROTIK_API_PASSWORD")
        if not password:
            return {"ok": False, "detail": "Configura MIKROTIK_API_PASSWORD en el servidor Django para consultar consumo en vivo."}
        api = connect(host=os.environ.get("MIKROTIK_API_HOST", "192.168.1.2"),
                      username=os.environ.get("MIKROTIK_API_USER", "admin"), password=password,
                      port=int(os.environ.get("MIKROTIK_API_PORT", "8728")), timeout=3)
        queue = select_queue(list(api("/queue/simple/print", stats="",
            **{".proplist": ".id,name,target,disabled,bytes"})), ip)
        upload, download = counters(queue)
        return {"ok": True, "queue_id": str(queue[".id"]), "ip": ip,
                "upload_bytes": str(upload), "download_bytes": str(download),
                "sampled_at": time.time()}
    except ValueError as exc:
        return {"ok": False, "detail": str(exc)}
    except Exception:
        logging.getLogger(__name__).warning("No se pudo leer el consumo en vivo del MikroTik")
        return {"ok": False, "detail": "No fue posible consultar el consumo en vivo."}
    finally:
        if api is not None:
            try:
                api.close()
            except Exception:
                pass
