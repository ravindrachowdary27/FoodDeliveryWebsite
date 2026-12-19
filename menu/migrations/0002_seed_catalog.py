from django.db import migrations


CATEGORY_DATA = {
    "breakfast": {
        "tagline": "Slow mornings, happy plates.",
        "image_url": "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?auto=format&fit=crop&w=800&q=80",
    },
    "lunch": {
        "tagline": "A proper meal, made with love.",
        "image_url": "https://images.unsplash.com/photo-1546833999-b9f581a1996d?auto=format&fit=crop&w=800&q=80",
    },
    "dinner": {
        "tagline": "End the day on a delicious note.",
        "image_url": "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?auto=format&fit=crop&w=800&q=80",
    },
}

ITEMS = {
    "breakfast": [
        ("Idli", "Soft, cloud-light idlis with coconut chutney and sambar.", "40", True),
        ("Masala Dosa", "Crisp rice crepe filled with our gently spiced potato masala.", "70", True),
        ("Plain Dosa", "A golden, paper-thin classic with fresh chutneys.", "55", False),
        ("Ghee Dosa", "Crisp dosa finished with a generous brush of pure ghee.", "80", True),
        ("Onion Dosa", "Crisp dosa topped with finely sliced onions and herbs.", "65", False),
        ("Rava Dosa", "Lacy semolina dosa with pepper, cumin and curry leaves.", "75", True),
        ("Pesarattu", "Andhra-style green gram dosa with ginger chutney.", "65", True),
        ("Upma", "Comforting semolina upma with vegetables and cashews.", "50", False),
        ("Pongal", "Creamy rice and lentils with pepper, cumin and ghee.", "60", True),
        ("Poori", "Fluffy golden pooris served with homestyle potato curry.", "65", False),
        ("Medu Vada", "Crisp outside, soft inside — served with sambar.", "45", True),
        ("Mysore Bonda", "Golden, fluffy fritters with a hint of green chilli.", "50", False),
        ("Set Dosa", "A soft, spongy pair served with vegetable saagu.", "60", False),
        ("Uttapam", "A soft rice pancake topped with tomato and onion.", "70", False),
    ],
    "lunch": [
        ("South Indian Meals", "A generous traditional banana-leaf style thali.", "160", True),
        ("Andhra Meals", "A spirited Andhra spread with dal, curries and rice.", "180", True),
        ("Pulihora", "Tangy tamarind rice tempered with peanuts and curry leaves.", "90", True),
        ("Lemon Rice", "Bright lemon rice with roasted peanuts and turmeric.", "80", True),
        ("Tomato Rice", "Fragrant rice cooked with ripe tomatoes and spices.", "90", True),
        ("Curd Rice", "Cooling rice with creamy curd and a gentle tempering.", "60", True),
        ("Sambar Rice", "Comforting rice simmered with vegetables and sambar.", "90", True),
        ("Tamarind Rice", "A homestyle favourite with a rich, tangy spice paste.", "85", True),
        ("Vegetable Biryani", "Long-grain rice layered with seasonal vegetables.", "150", True),
        ("Bisibele Bath", "Karnataka's warm rice, lentil and vegetable classic.", "110", True),
        ("Veg Pulao", "Fragrant basmati with garden vegetables and whole spices.", "120", True),
        ("Special Meals", "Our chef's special seasonal South Indian meal.", "220", True),
    ],
    "dinner": [
        ("Masala Dosa", "Crisp rice crepe filled with our gently spiced potato masala.", "70", True),
        ("Ghee Karam Dosa", "Ghee-roasted dosa with a lively house-made chilli podi.", "95", True),
        ("Pesarattu", "Andhra-style green gram dosa with ginger chutney.", "65", True),
        ("Plain Dosa", "A golden, paper-thin classic with fresh chutneys.", "55", False),
        ("Set Dosa", "A soft, spongy pair served with vegetable saagu.", "60", False),
        ("Onion Uttapam", "Thick, fluffy uttapam topped with onion and green chilli.", "80", False),
        ("Rava Dosa", "Lacy semolina dosa with pepper, cumin and curry leaves.", "75", True),
        ("Idli", "Soft, cloud-light idlis with coconut chutney and sambar.", "40", True),
        ("Chapati", "Soft whole-wheat chapatis served with seasonal curry.", "70", True),
        ("Parotta", "Flaky, layered parotta with homestyle vegetable kurma.", "90", True),
        ("Vegetable Biryani", "Long-grain rice layered with seasonal vegetables.", "150", True),
    ],
}

PHOTO_IDS = {
    "dosa": "photo-1668236543090-82eba5ee5976",
    "idli": "photo-1589301760014-d929f3979dbc",
    "meal": "photo-1546833999-b9f581a1996d",
    "rice": "photo-1512058564366-18510be2db19",
    "vada": "photo-1601050690597-df0568f70950",
    "default": "photo-1547592180-85f173990554",
}


def image_for(name, category):
    lowered = name.lower()
    if "dosa" in lowered or "uttapam" in lowered or "pesarattu" in lowered:
        key = "dosa"
    elif "idli" in lowered:
        key = "idli"
    elif "meal" in lowered or "thali" in lowered:
        key = "meal"
    elif "rice" in lowered or "bath" in lowered or "biryani" in lowered or "pulao" in lowered:
        key = "rice"
    elif "vada" in lowered or "bonda" in lowered:
        key = "vada"
    else:
        key = "default"
    return f"https://images.unsplash.com/{PHOTO_IDS[key]}?auto=format&fit=crop&w=800&q=80"


def seed_catalog(apps, schema_editor):
    Category = apps.get_model("menu", "FoodCategory")
    FoodItem = apps.get_model("menu", "FoodItem")
    Offer = apps.get_model("menu", "Offer")
    for category_name, values in CATEGORY_DATA.items():
        category, _ = Category.objects.get_or_create(
            name=category_name, defaults=values
        )
        for name, description, price, popular in ITEMS[category_name]:
            FoodItem.objects.get_or_create(
                category=category,
                name=name,
                defaults={
                    "description": description,
                    "price": price,
                    "image_url": image_for(name, category_name),
                    "rating": "4.8" if popular else "4.6",
                    "is_vegetarian": True,
                    "is_available": True,
                    "is_popular": popular,
                },
            )
    Offer.objects.get_or_create(
        code="OORU10",
        defaults={
            "title": "A little welcome treat",
            "description": "Take 10% off your first big family-style order.",
            "discount_percent": 10,
            "minimum_order": "250.00",
            "is_active": True,
        },
    )
    Offer.objects.get_or_create(
        code="LUNCHLOVE",
        defaults={
            "title": "Lunch, on us",
            "description": "A little thank-you for making lunch special.",
            "discount_percent": 15,
            "minimum_order": "350.00",
            "is_active": True,
        },
    )


class Migration(migrations.Migration):
    dependencies = [("menu", "0001_initial")]

    operations = [migrations.RunPython(seed_catalog, migrations.RunPython.noop)]
