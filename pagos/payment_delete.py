from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Pagos
from .serializers import PagosSerializer
from .payment_history import MONTH_FIELDS, deletion_values


class DeleteLatestPayment(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def delete(self, request, pk):
        if request.user.pk != 1:
            return Response({"detail": "Solo el usuario 1 puede eliminar pagos."}, status=403)
        payment = get_object_or_404(Pagos.objects.select_for_update(), id_cliente_id=pk)
        fields = [field for month in MONTH_FIELDS for field in (month, month + "_p")] + ["ultimo_pago", "ultimo_pago_p"]
        serialized = PagosSerializer(payment).data
        expected = request.data.get("snapshot")
        if not isinstance(expected, dict) or any(field not in expected or expected[field] != serialized[field] for field in fields):
            return Response({"detail": "Los pagos cambiaron. Actualiza el detalle antes de eliminar."}, status=409)
        try:
            values = deletion_values(payment, request.data.get("mes"))
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)
        # Compare the complete payment snapshot to reject a concurrent edit.
        original = {field: getattr(payment, field) for field in fields}
        if Pagos.objects.filter(pk=payment.pk, **original).update(**values) != 1:
            return Response({"detail": "Los pagos cambiaron. Actualiza el detalle antes de eliminar."}, status=409)
        payment.refresh_from_db()
        return Response(PagosSerializer(payment).data)
