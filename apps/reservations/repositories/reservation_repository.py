from apps.reservations.models import Reservation


class ReservationRepository:
    @staticmethod
    def for_user(user):
        return Reservation.objects.filter(tenant=user) | Reservation.objects.filter(
            listing__owner=user
        )
