from django.db import migrations

# Cities subscribers can practice in, each framed on its built-up area. They have no daily
# games: the daily game stays in Romania (the default region).
CITIES = [
    {
        "key": "bucuresti",
        "name": "București",
        "south": 44.36,
        "west": 25.98,
        "north": 44.52,
        "east": 26.24,
        "score_scale_m": 3000,
        "min_spacing_m": 2000,
    },
    {
        "key": "bacau",
        "name": "Bacău",
        "south": 46.52,
        "west": 26.86,
        "north": 46.61,
        "east": 26.96,
        "score_scale_m": 1500,
        "min_spacing_m": 1000,
    },
    {
        "key": "galati",
        "name": "Galați",
        "south": 45.40,
        "west": 27.96,
        "north": 45.48,
        "east": 28.07,
        "score_scale_m": 1500,
        "min_spacing_m": 1000,
    },
    {
        "key": "satu-mare",
        "name": "Satu Mare",
        "south": 47.76,
        "west": 22.83,
        "north": 47.82,
        "east": 22.94,
        "score_scale_m": 1500,
        "min_spacing_m": 1000,
    },
    {
        "key": "zalau",
        "name": "Zalău",
        "south": 47.165,
        "west": 23.02,
        "north": 47.21,
        "east": 23.10,
        "score_scale_m": 1000,
        "min_spacing_m": 600,
    },
    {
        "key": "husi",
        "name": "Huși",
        "south": 46.655,
        "west": 28.035,
        "north": 46.69,
        "east": 28.085,
        "score_scale_m": 600,
        "min_spacing_m": 400,
    },
]


def add_cities(apps, schema_editor):
    Region = apps.get_model("games_geo", "Region")
    for city in CITIES:
        Region.objects.update_or_create(
            key=city["key"], defaults={**city, "is_active": True, "has_daily_game": False}
        )


class Migration(migrations.Migration):
    dependencies = [("games_geo", "0005_region_has_daily_game")]

    operations = [migrations.RunPython(add_cities, migrations.RunPython.noop)]
