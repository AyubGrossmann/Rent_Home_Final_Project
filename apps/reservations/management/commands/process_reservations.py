from django.core.management.base import BaseCommand
from apps.reservations.services.reservation_service import ReservationService


class Command(BaseCommand):
    help = "Истекает просроченные PENDING-заявки и завершает выехавшие бронирования."

    def handle(self, *args, **options):
        result = ReservationService.process_reservations()
        self.stdout.write(self.style.SUCCESS(
            f"Expired: {result['expired_count']}; completed: {result['completed_count']}"
        ))
