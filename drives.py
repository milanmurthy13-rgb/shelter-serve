"""Drive templates and volunteer actions. Edit these to match the shelter's real needs."""

# Each item: (name, unit, amount needed, amount already on hand)
TEMPLATES = {
    "breakfast": {
        "icon": "🍳",
        "name": "Breakfast Drive",
        "blurb": "A hot breakfast for Saturday morning guests.",
        "food": True, "serves": 60, "unit_word": "guests fed",
        "items": [
            ("Eggs", "dozen", 10, 4), ("Bread", "loaves", 12, 12), ("Oatmeal", "lb", 8, 3),
            ("Bananas", "bunches", 10, 10), ("Orange juice", "gallons", 6, 2), ("Paper plates", "packs of 50", 2, 2),
        ],
    },
    "brunch": {
        "icon": "🥞",
        "name": "Sunday Brunch",
        "blurb": "Pancakes, sausage and fruit for the monthly brunch.",
        "food": True, "serves": 75, "unit_word": "guests fed",
        "items": [
            ("Pancake mix", "boxes", 10, 6), ("Syrup", "bottles", 8, 8), ("Sausage links", "packs", 12, 5),
            ("Fruit cups", "cases", 4, 1), ("Coffee", "lb", 5, 5), ("Cups", "sleeves", 4, 2),
        ],
    },
    "hygiene": {
        "icon": "🧼",
        "name": "Hygiene Drive",
        "blurb": "Personal care kits handed out at intake.",
        "food": False, "serves": 80, "unit_word": "kits assembled",
        "items": [
            ("Toothbrushes", "each", 80, 52), ("Toothpaste", "tubes", 80, 80), ("Deodorant", "sticks", 80, 31),
            ("Bar soap", "bars", 80, 80), ("Shampoo", "bottles", 80, 44), ("Socks", "pairs", 160, 90),
        ],
    },
    "cleaning": {
        "icon": "🧹",
        "name": "Cleaning Products Drive",
        "blurb": "Restock the supply closet for dorms and bathrooms.",
        "food": False, "serves": 120, "unit_word": "beds kept clean",
        "items": [
            ("Disinfectant spray", "cans", 24, 24), ("Trash bags", "boxes", 10, 3), ("Mop heads", "each", 8, 2),
            ("Nitrile gloves", "boxes", 12, 12), ("Paper towels", "rolls", 48, 20), ("Laundry detergent", "jugs", 10, 4),
        ],
    },
    "winter": {
        "icon": "🧣",
        "name": "Winter Clothing Drive",
        "blurb": "Warm layers before the first freeze.",
        "food": False, "serves": 50, "unit_word": "guests outfitted",
        "items": [
            ("Coats", "each", 50, 18), ("Gloves", "pairs", 50, 50), ("Beanies", "each", 50, 37),
            ("Blankets", "each", 40, 12), ("Thermal socks", "pairs", 100, 100),
        ],
    },
}

# The picture shown under each item name. Items not listed here get a gift box.
ICONS = {
    "Eggs": "🥚", "Bread": "🍞", "Oatmeal": "🥣", "Bananas": "🍌", "Orange juice": "🍊", "Paper plates": "🍽️",
    "Pancake mix": "🥞", "Syrup": "🍯", "Sausage links": "🌭", "Fruit cups": "🍓", "Coffee": "☕️", "Cups": "🥤",
    "Toothbrushes": "🪥", "Toothpaste": "🦷", "Deodorant": "🌸", "Bar soap": "🧼", "Shampoo": "🧴", "Socks": "🧦",
    "Disinfectant spray": "🫧", "Trash bags": "🗑️", "Mop heads": "🧹", "Nitrile gloves": "🧤",
    "Paper towels": "🧻", "Laundry detergent": "🧺",
    "Coats": "🧥", "Gloves": "🧤", "Beanies": "🧢", "Blankets": "🛏️", "Thermal socks": "🧦",
}

# "spots" is the most volunteers each action can take per drive.
ACTIONS = [
    {"id": "shopping", "name": "Shopping", "icon": "🛒", "hours": 1.5, "spots": 4, "food_only": False,
     "desc": "Buy the items marked Need more and bring the receipts."},
    {"id": "cooking", "name": "Cooking", "icon": "🍳", "hours": 2.5, "spots": 5, "food_only": True,
     "desc": "Prep and cook in the shelter kitchen before service."},
    {"id": "serving", "name": "Serving", "icon": "🍽️", "hours": 2, "spots": 6, "food_only": False,
     "desc": "Hand out meals or supplies to guests on the day."},
    {"id": "delivering", "name": "Delivering", "icon": "📦", "hours": 1, "spots": 3, "food_only": False,
     "desc": "Drop donated items off at the shelter intake door."},
    {"id": "transportation", "name": "Transportation", "icon": "🚐", "hours": 1, "spots": 3, "food_only": False,
     "desc": "Drive other volunteers or pick up bulk donations."},
]
