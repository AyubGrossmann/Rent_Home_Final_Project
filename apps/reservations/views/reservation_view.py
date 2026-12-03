from rest_framework import viewsets, permissions, decorators, response, status
from rest_framework.exceptions import ValidationError
from apps.reservations.models import Reservation
from apps.reservations.serializers import ReservationSerializer
from apps.reservations.services.reservation_service import ReservationService


class ReservationViewSet(viewsets.ModelViewSet):
    serializer_class = ReservationSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Reservation.objects.none()

        user = self.request.user
        return Reservation.objects.filter(tenant=user) | Reservation.objects.filter(
            listing__owner=user
        )

    def perform_create(self, serializer):
        listing = serializer.validated_data["listing"]
        if listing.owner_id == self.request.user.id:
            raise ValidationError("Нельзя бронировать собственное объявление.")
        if not self.request.user.groups.filter(name="Tenant").exists():
            raise ValidationError("Создавать бронирование может арендатор.")
        serializer.save(tenant=self.request.user)

    def perform_update(self, serializer):
        reservation = self.get_object()
        if reservation.tenant_id != self.request.user.id:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Изменять бронирование может только арендатор.")
        serializer.save()

    def perform_destroy(self, instance):
        from rest_framework.exceptions import PermissionDenied
        if instance.tenant_id != self.request.user.id:
            raise PermissionDenied("Удалить бронирование может только арендатор.")
        ReservationService.cancel(instance, self.request.user)

    @decorators.action(detail=True, methods=["post"], url_path="change-status")
    def change_status(self, request, pk=None):
        reservation = self.get_object()
        updated = ReservationService.change_status(
            reservation, request.user, request.data.get("status")
        )
        return response.Response(self.get_serializer(updated).data)

    @decorators.action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        reservation = self.get_object()
        updated = ReservationService.cancel(reservation, request.user)
        return response.Response(self.get_serializer(updated).data)

    @decorators.action(detail=False, methods=["post"], permission_classes=[permissions.IsAdminUser])
    def update_finished(self, request):
        count = ReservationService.complete_finished_reservations()
        return response.Response({"completed_count": count}, status=status.HTTP_200_OK)
