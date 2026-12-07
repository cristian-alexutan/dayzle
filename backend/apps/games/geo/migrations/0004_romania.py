from django.db import migrations, models

# A simplified border of Romania as [lat, lng] points, clockwise from the border with Hungary
# and Serbia near Beba Veche. Accurate to a few kilometres, so locations also keep
# rules.OUTLINE_MARGIN_M from it.
ROMANIA_OUTLINE = [
    # Hungary
    [46.12, 20.26],
    [46.15, 20.73],
    [46.26, 21.03],
    [46.42, 21.18],
    [46.62, 21.29],
    [46.75, 21.52],
    [46.93, 21.66],
    [47.07, 21.86],
    [47.30, 21.95],
    [47.48, 22.03],
    [47.62, 22.20],
    [47.71, 22.31],
    [47.79, 22.62],
    [47.84, 22.86],
    [47.95, 22.89],
    # Ukraine: the Tisa, Maramureș and Bukovina
    [48.02, 23.15],
    [47.98, 23.55],
    [47.94, 23.88],
    [47.96, 24.22],
    [47.84, 24.55],
    [47.73, 24.88],
    [47.85, 25.13],
    [47.94, 25.45],
    [47.95, 25.80],
    [47.98, 26.02],
    [48.08, 26.27],
    [48.25, 26.62],
    # Moldova: the Prut
    [48.24, 26.83],
    [48.08, 27.05],
    [47.88, 27.27],
    [47.66, 27.47],
    [47.43, 27.63],
    [47.21, 27.77],
    [47.02, 28.05],
    [46.80, 28.10],
    [46.55, 28.15],
    [46.30, 28.12],
    [46.05, 28.08],
    [45.78, 28.18],
    [45.47, 28.21],
    # Ukraine: the Danube and its Chilia arm
    [45.29, 28.45],
    [45.31, 28.80],
    [45.33, 29.00],
    [45.40, 29.30],
    [45.22, 29.72],
    # The Black Sea, about 10 km off the coast: it's no border, so the coast keeps no margin
    [45.20, 29.88],
    [44.90, 29.80],
    [44.68, 29.20],
    [44.40, 28.90],
    [44.17, 28.82],
    [43.95, 28.78],
    [43.74, 28.75],
    # Bulgaria: across Dobruja from Vama Veche, then the Danube
    [43.74, 28.58],
    [43.82, 28.20],
    [43.97, 27.82],
    [44.05, 27.55],
    [44.10, 27.35],
    [44.15, 27.25],
    [44.07, 26.85],
    [44.02, 26.50],
    [43.90, 26.10],
    [43.81, 25.75],
    [43.63, 25.37],
    [43.68, 25.05],
    [43.72, 24.80],
    [43.75, 24.45],
    [43.72, 24.12],
    [43.77, 23.80],
    [43.82, 23.45],
    [43.88, 23.15],
    [43.93, 23.00],
    [44.00, 22.905],
    [44.10, 22.78],
    [44.22, 22.68],
    # Serbia: the Danube and the Iron Gates, then the Banat
    [44.48, 22.58],
    [44.63, 22.63],
    [44.72, 22.40],
    [44.62, 22.20],
    [44.68, 21.95],
    [44.73, 21.66],
    [44.81, 21.38],
    [45.03, 21.48],
    [45.18, 21.28],
    [45.30, 20.98],
    [45.50, 20.80],
    [45.68, 20.75],
    [45.85, 20.68],
    [46.00, 20.50],
]

ROMANIA = {
    "key": "romania",
    "name": "România",
    "south": 43.6,
    "west": 20.2,
    "north": 48.3,
    "east": 29.8,
    # 10 km off → 905 points, 50 km → 607, 100 km → 368, 200 km → 135.
    "score_scale_m": 100_000,
    "min_spacing_m": 50_000,
    "outline": ROMANIA_OUTLINE,
    "is_active": True,
}


def add_romania(apps, schema_editor):
    """Romania becomes the default region. Cluj-Napoca stays playable with ?region=."""
    Region = apps.get_model("games_geo", "Region")
    Region.objects.filter(is_default=True).update(is_default=False)
    Region.objects.update_or_create(key=ROMANIA["key"], defaults={**ROMANIA, "is_default": True})


def make_cluj_default_again(apps, schema_editor):
    Region = apps.get_model("games_geo", "Region")
    Region.objects.filter(key=ROMANIA["key"]).update(is_default=False)
    Region.objects.filter(key="cluj-napoca").update(is_default=True)


class Migration(migrations.Migration):
    dependencies = [("games_geo", "0003_geopuzzle_score_scale")]

    operations = [
        migrations.AddField(
            model_name="region",
            name="outline",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.RunPython(add_romania, make_cluj_default_again),
    ]
