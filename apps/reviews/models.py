from django.conf import settings
from django.db import models
from apps.listings.models import Listing
from apps.reservations.models import Reservation


class Review(models.Model):
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="reviews")
    reservation = models.OneToOneField(
        Reservation, on_delete=models.CASCADE, related_name="review"
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.listing.title}: {self.rating}/5"
