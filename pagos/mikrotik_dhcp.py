def read_dhcp_clients(api):
    try:
        devices = []
        for row in api.path("/ip/dhcp-server/lease").select():
            if not isinstance(row, dict):
                continue
            devices.append({
                "id": str(row.get(".id", "")),
                "hostname": row.get("host-name") or None,
                "ip": row.get("active-address") or row.get("address"),
                "mac": row.get("active-mac-address") or row.get("mac-address"),
                "status": row.get("status") or "unknown",
                "server": row.get("server"),
                "last_seen": row.get("last-seen"),
                "expires_after": row.get("expires-after"),
                "disabled": str(row.get("disabled", False)).lower() in ("true", "yes", "1"),
                "dynamic": str(row.get("dynamic", False)).lower() in ("true", "yes", "1"),
            })
        devices.sort(key=lambda item: (item["status"] != "bound", item["hostname"] or item["ip"] or ""))
        return {"ok": True, "devices": devices, "bound_count": sum(item["status"] == "bound" and not item["disabled"] for item in devices)}
    except Exception:
        return {"ok": False, "devices": [], "detail": "No se pudieron consultar las concesiones DHCP. Comprueba los permisos de lectura del usuario API."}
