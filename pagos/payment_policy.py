from datetime import timedelta

CUT_AFTER_DAYS = 33


def payment_cut_status(last_payment, grace_until, today):
    grace_active = grace_until is not None and grace_until >= today
    overdue = last_payment is not None and last_payment <= today - timedelta(days=CUT_AFTER_DAYS)
    return {"prorroga_vigente": grace_active, "pendiente_corte": overdue and not grace_active}
