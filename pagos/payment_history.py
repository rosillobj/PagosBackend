MONTH_FIELDS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")


def latest_month(payment):
    dated = [(getattr(payment, month), month) for month in MONTH_FIELDS if getattr(payment, month, None) is not None]
    return max(dated)[1] if dated else None


def deletion_values(payment, month):
    if not month or month != latest_month(payment):
        raise ValueError("Solo se puede eliminar el mes más reciente.")
    previous = [(getattr(payment, key), key) for key in MONTH_FIELDS if key != month and getattr(payment, key, None) is not None]
    date, key = max(previous) if previous else (None, None)
    return {month: None, month + "_p": None, "ultimo_pago": date, "ultimo_pago_p": getattr(payment, key + "_p") if key else None}
