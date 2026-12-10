from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("listings", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="listingview",
            name="visitor_key",
            field=models.CharField(blank=True, max_length=64, null=True),
        ),
        migrations.AddConstraint(
            model_name="listingview",
            constraint=models.UniqueConstraint(
                fields=("listing", "visitor_key"),
                name="unique_listing_visitor_view",
            ),
        ),
    ]
