from rest_framework import viewsets, permissions, decorators, response, status
from rest_framework.exceptions import PermissionDenied, ValidationError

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
        return Reservation.objects.filter(tenant=user) | Reservation.objects.filter(listing__owner=user)

    def perform_create(self, serializer):
        listing = serializer.validated_data["listing"]
        if not self.request.user.groups.filter(name="Tenant").exists():
            raise ValidationError("Создавать бронирование может арендатор.")
        reservation = ReservationService.create_reservation(
            listing_id=listing.pk, tenant=self.request.user,
            start_date=serializer.validated_data["start_date"],
            end_date=serializer.validated_data["end_date"],
        )
        self._created_reservation = reservation

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        output = self.get_serializer(self._created_reservation)
        headers = self.get_success_headers(output.data)
        return response.Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    def perform_update(self, serializer):
        reservation = self.get_object()
        self._updated_reservation = ReservationService.update_reservation(
            reservation, self.request.user, serializer.validated_data
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return response.Response(self.get_serializer(self._updated_reservation).data)

    def perform_destroy(self, instance):
        ReservationService.cancel(instance, self.request.user)

    @decorators.action(detail=True, methods=["post"], url_path="change-status")
    def change_status(self, request, pk=None):
        reservation = self.get_object()
        updated = ReservationService.change_status(reservation, request.user, request.data.get("status"))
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
