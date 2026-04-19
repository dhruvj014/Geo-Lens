"""Seed script: generates 10K+ synthetic venues across a metro area and demo users.

Usage: python -m scripts.seed_data
Run from backend/ directory.
"""

import sys
import os
import random
import math

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import Base, ensure_sync_schema
from app.models.venue import Venue
from app.models.user import User, UserInteraction

settings = get_settings()
engine = create_engine(settings.database_url_sync)

# --- Venue generation data ---

CATEGORIES = {
    "cafe": {
        "prefixes": ["The", "Little", "Golden", "Urban", "Morning", "Sunny", "Velvet", "Rustic", "Cozy", "Blue"],
        "names": ["Bean", "Brew", "Cup", "Roast", "Grind", "Drip", "Leaf", "Kettle", "Mug", "Espresso"],
        "suffixes": ["Cafe", "Coffee", "Coffee House", "Roasters", "Coffee Lab", "Coffee Co.", "Coffeehouse", ""],
        "descriptors": [
            "cozy spot for remote work with fast wifi",
            "artisanal coffee with house-roasted beans",
            "quiet atmosphere perfect for studying",
            "specialty lattes and fresh pastries",
            "minimalist space with excellent pour-over",
            "warm neighborhood cafe with local art",
            "third-wave coffee shop with single-origin beans",
            "sunlit corner cafe with outdoor seating",
            "hip coffee bar with cold brew on tap",
            "family-run cafe with homemade baked goods",
        ],
    },
    "restaurant": {
        "prefixes": ["The", "Casa", "La", "Chef's", "Old", "New", "Grand", "Royal", "Silver", "Red"],
        "names": ["Table", "Kitchen", "Plate", "Fork", "Spoon", "Garden", "Flame", "Olive", "Basil", "Pepper"],
        "suffixes": ["Restaurant", "Bistro", "Grill", "Eatery", "Dining", "Kitchen", "Tavern", ""],
        "descriptors": [
            "farm-to-table dining with seasonal menu",
            "upscale casual with craft cocktails",
            "intimate space for date nights",
            "family-friendly with kids menu",
            "contemporary cuisine with tasting menu",
            "hearty comfort food and local beers",
            "fresh seafood with harbor views",
            "wood-fired pizzas and Italian classics",
            "modern fusion combining Asian and Latin flavors",
            "brunch spot with creative egg dishes",
        ],
    },
    "bar": {
        "prefixes": ["The", "Dark", "Iron", "Copper", "Hidden", "Midnight", "Neon", "Secret", "Lucky", "Old"],
        "names": ["Barrel", "Flask", "Tap", "Pint", "Pour", "Still", "Hop", "Vine", "Cork", "Draft"],
        "suffixes": ["Bar", "Lounge", "Pub", "Taproom", "Speakeasy", "Saloon", "Tavern", ""],
        "descriptors": [
            "craft cocktail bar with rotating seasonal menu",
            "dive bar with live music every weekend",
            "rooftop bar with skyline views",
            "whiskey bar with 200+ selections",
            "neighborhood pub with trivia nights",
            "wine bar with sommelier-curated list",
            "sports bar with big screens and wings",
            "speakeasy-style bar with prohibition-era cocktails",
            "beer garden with local microbrews",
            "intimate lounge with jazz performances",
        ],
    },
    "gym": {
        "prefixes": ["Iron", "Peak", "Core", "Flex", "Power", "Elite", "Prime", "Titan", "Apex", "Atlas"],
        "names": ["Fitness", "Gym", "Strength", "Athletics", "Training", "Performance", "Body", "Muscle", "Fit", "Sport"],
        "suffixes": ["Center", "Club", "Studio", "Hub", "Lab", "Zone", "Complex", ""],
        "descriptors": [
            "full-service gym with personal training",
            "CrossFit box with coached classes",
            "24/7 access with modern equipment",
            "yoga and pilates studio with heated rooms",
            "boutique fitness with group classes",
            "powerlifting gym with competition platforms",
            "functional training facility with turf area",
            "rock climbing gym with bouldering walls",
            "martial arts and boxing gym",
            "wellness center with pool and sauna",
        ],
    },
    "park": {
        "prefixes": ["Green", "Riverside", "Sunset", "Oak", "Maple", "Cedar", "Pine", "Willow", "Harbor", "Lake"],
        "names": ["Park", "Gardens", "Commons", "Green", "Fields", "Meadow", "Grove", "Woods", "Plaza", "Square"],
        "suffixes": ["", "Park", "Recreation Area", "Nature Preserve", ""],
        "descriptors": [
            "spacious park with walking trails and picnic areas",
            "botanical garden with seasonal flower displays",
            "waterfront park with scenic jogging paths",
            "dog-friendly park with off-leash area",
            "community park with playground and sports courts",
            "urban oasis with mature trees and quiet benches",
            "sculpture garden with art installations",
            "nature preserve with bird watching trails",
            "hilltop park with panoramic city views",
            "park with outdoor amphitheater and events",
        ],
    },
    "library": {
        "prefixes": ["Central", "Main", "Downtown", "Heritage", "Community", "Public", "Municipal", "Metro", "City", "Grand"],
        "names": ["Library", "Reading Room", "Book House", "Archives", "Learning Center", "Knowledge Hub", "Athenaeum", "Literary", "Study", "Resource"],
        "suffixes": ["", "Library", "Center", ""],
        "descriptors": [
            "modern library with coworking spaces and fast wifi",
            "historic reading room with rare book collection",
            "community library with maker space and 3D printers",
            "quiet study environment with private rooms",
            "library with extensive digital media collection",
            "children's library with story time programs",
            "research library with academic databases",
            "multilingual library with language learning resources",
            "library with art gallery and cultural programs",
            "branch library with computer lab and tutoring",
        ],
    },
    "coworking": {
        "prefixes": ["The", "Open", "Common", "Shared", "Hub", "Hive", "Nest", "Base", "Launch", "Work"],
        "names": ["Space", "Desk", "Office", "Studio", "Lab", "Collective", "Quarters", "Loft", "Workshop", "Den"],
        "suffixes": ["Coworking", "Workspace", "Office", "Hub", "Studio", ""],
        "descriptors": [
            "modern coworking with standing desks and phone booths",
            "creative workspace with event space",
            "affordable hot desks with 24/7 access",
            "premium coworking with private offices",
            "startup-friendly space with mentorship programs",
            "tech-focused workspace with gigabit internet",
            "community coworking with kitchen and lounge",
            "quiet professional space with meeting rooms",
            "artistic workspace with gallery and studios",
            "coworking with rooftop terrace and city views",
        ],
    },
    "bookstore": {
        "prefixes": ["The", "Little", "Open", "Old", "New", "First", "Last", "Corner", "Village", "Ink"],
        "names": ["Page", "Chapter", "Book", "Story", "Word", "Shelf", "Spine", "Binding", "Quill", "Reed"],
        "suffixes": ["Books", "Bookshop", "Bookstore", "& Co.", ""],
        "descriptors": [
            "independent bookstore with curated selections",
            "used bookshop with rare first editions",
            "bookstore cafe with reading nooks",
            "children's bookstore with author events",
            "academic bookstore with scholarly titles",
            "comic book store with graphic novels",
            "bookstore with vinyl records and zines",
            "neighborhood bookshop with book club",
            "travel bookstore with maps and guides",
            "bookstore with poetry readings and open mic",
        ],
    },
    "museum": {
        "prefixes": ["National", "City", "Modern", "Contemporary", "Natural", "Heritage", "Cultural", "Metropolitan", "Royal", "Grand"],
        "names": ["Museum", "Gallery", "Institute", "Center", "Exhibition", "Collection", "Arts", "History", "Science", "Discovery"],
        "suffixes": ["Museum", "Gallery", "Center", "Institute", ""],
        "descriptors": [
            "contemporary art museum with rotating exhibitions",
            "natural history museum with dinosaur fossils",
            "interactive science museum for all ages",
            "local history museum with period artifacts",
            "photography gallery with emerging artists",
            "modern art museum with sculpture garden",
            "children's museum with hands-on exhibits",
            "technology museum with innovation showcases",
            "maritime museum with ship models and nautical history",
            "cultural center with indigenous art collection",
        ],
    },
    "shopping": {
        "prefixes": ["Central", "Grand", "Market", "Urban", "Village", "Metro", "City", "Plaza", "Harbor", "Riverside"],
        "names": ["Market", "Mall", "Square", "Plaza", "Bazaar", "Emporium", "Arcade", "Gallery", "Center", "Row"],
        "suffixes": ["Shopping", "Center", "Mall", "Market", ""],
        "descriptors": [
            "outdoor market with local artisans and food vendors",
            "vintage and thrift stores with unique finds",
            "farmers market with fresh organic produce",
            "designer boutiques with curated fashion",
            "antique mall with collectibles and furniture",
            "craft market with handmade goods",
            "flea market with bargains and street food",
            "specialty food market with international goods",
            "art market with paintings and handmade jewelry",
            "night market with street food and entertainment",
        ],
    },
}

# NYC metropolitan area bounding box (approximate)
NYC_CENTER = (40.7580, -73.9855)
NYC_SPREAD = 0.12  # ~13km spread


def random_point_around(center: tuple[float, float], spread: float) -> tuple[float, float]:
    angle = random.uniform(0, 2 * math.pi)
    r = spread * math.sqrt(random.uniform(0, 1))
    lat = center[0] + r * math.cos(angle)
    lng = center[1] + r * math.sin(angle) / math.cos(math.radians(center[0]))
    return round(lat, 6), round(lng, 6)


def generate_venue_name(category_data: dict) -> str:
    prefix = random.choice(category_data["prefixes"])
    name = random.choice(category_data["names"])
    suffix = random.choice(category_data["suffixes"])
    parts = [prefix, name]
    if suffix:
        parts.append(suffix)
    return " ".join(parts)


def generate_description(category: str, category_data: dict, name: str) -> str:
    base = random.choice(category_data["descriptors"])
    return f"{name}: {base}"


def generate_address(lat: float, lng: float) -> str:
    num = random.randint(1, 999)
    streets = [
        "Broadway", "5th Ave", "Park Ave", "Madison Ave", "Lexington Ave",
        "Amsterdam Ave", "Columbus Ave", "7th Ave", "3rd Ave", "2nd Ave",
        "Main St", "Oak St", "Elm St", "Maple Dr", "Cedar Ln",
        "Washington St", "Franklin St", "Spring St", "Hudson St", "Canal St",
    ]
    return f"{num} {random.choice(streets)}, New York, NY"


def seed_venues(session: Session, count: int = 10500):
    print(f"Generating {count} venues...")
    categories = list(CATEGORIES.keys())
    venues = []
    seen_names = set()

    for i in range(count):
        cat = random.choice(categories)
        cat_data = CATEGORIES[cat]
        name = generate_venue_name(cat_data)

        # Ensure unique names by appending a number if needed
        original_name = name
        counter = 1
        while name in seen_names:
            name = f"{original_name} {counter}"
            counter += 1
        seen_names.add(name)

        lat, lng = random_point_around(NYC_CENTER, NYC_SPREAD)
        desc = generate_description(cat, cat_data, name)

        venue = Venue(
            name=name,
            description=desc,
            category=cat,
            address=generate_address(lat, lng),
            lat=lat,
            lng=lng,
            geom=f"SRID=4326;POINT({lng} {lat})",
            rating=round(random.uniform(2.5, 5.0), 1),
            price_level=random.randint(1, 4),
            metadata_={
                "source": "synthetic",
                "tags": random.sample(
                    ["wifi", "outdoor", "quiet", "lively", "pet-friendly", "family", "romantic", "trendy", "historic", "accessible"],
                    k=random.randint(1, 4),
                ),
            },
        )
        venues.append(venue)

        if (i + 1) % 2000 == 0:
            print(f"  Generated {i + 1}/{count}")

    session.add_all(venues)
    session.commit()
    print(f"Inserted {len(venues)} venues.")
    return venues


def seed_users(session: Session):
    users = [
        User(username="alice", email="alice@example.com"),
        User(username="bob", email="bob@example.com"),
        User(username="carol", email="carol@example.com"),
        User(username="dave", email="dave@example.com"),
        User(username="eve", email="eve@example.com"),
    ]
    session.add_all(users)
    session.commit()
    print(f"Created {len(users)} demo users.")
    return users


def seed_interactions(session: Session, users: list[User], venue_count: int):
    print("Generating user interactions...")
    interaction_types = ["view", "like", "visit", "review"]
    interactions = []

    for user in users:
        # Each user interacts with 20-80 random venues
        n = random.randint(20, 80)
        venue_ids = random.sample(range(1, venue_count + 1), min(n, venue_count))
        for vid in venue_ids:
            itype = random.choice(interaction_types)
            rating = round(random.uniform(1, 5), 1) if itype == "review" else None
            interactions.append(UserInteraction(
                user_id=user.id,
                venue_id=vid,
                interaction_type=itype,
                rating=rating,
            ))

    session.add_all(interactions)
    session.commit()
    print(f"Created {len(interactions)} interactions.")


def compute_embeddings(session: Session, batch_size: int = 512):
    """Compute embeddings for all venues that don't have them yet."""
    from app.services.embedding import EmbeddingService

    emb = EmbeddingService()
    venues = session.query(Venue).filter(Venue.embedding.is_(None)).all()
    total = len(venues)
    print(f"Computing embeddings for {total} venues...")

    for i in range(0, total, batch_size):
        batch = venues[i : i + batch_size]
        texts = [f"{v.name} - {v.category} - {v.description}" for v in batch]
        vecs = emb.encode_batch(texts, batch_size=batch_size)
        for v, vec in zip(batch, vecs):
            v.embedding = vec.tolist()
        session.commit()
        print(f"  Embedded {min(i + batch_size, total)}/{total}")

    print("Embeddings complete.")


def main():
    try:
        ensure_sync_schema(engine)
    except OperationalError as e:
        print(
            "\nCould not connect to PostgreSQL. Check:\n"
            f"  DATABASE_URL_SYNC={settings.database_url_sync!r}\n"
            "  1) docker compose up -d (from repo root)\n"
            "  2) Host port must match docker-compose (default 5433, not 5432)\n"
            "  3) If the DB was initialized with a different password: docker compose down -v && docker compose up -d\n",
            file=sys.stderr,
        )
        raise SystemExit(1) from e

    with Session(engine) as session:
        venue_count = session.query(Venue).count()
        user_count = session.query(User).count()
        interaction_count = session.query(UserInteraction).count()

        if venue_count > 0 and user_count > 0 and interaction_count > 0:
            print("Database already seeded.")
            print("To re-seed from scratch: docker compose down -v && docker compose up -d, then run this again.")
            compute_embeddings(session)
            print("\nDone (filled missing venue embeddings if any).")
            return

        if venue_count == 0:
            seed_venues(session)
            venue_count = session.query(Venue).count()
        else:
            print(f"Resuming seed: {venue_count} venues already in database.")

        if user_count == 0:
            users = seed_users(session)
            seed_interactions(session, users, venue_count)
        elif interaction_count == 0:
            users = session.query(User).order_by(User.id).all()
            seed_interactions(session, users, venue_count)

        compute_embeddings(session)

    print("\nSeeding complete!")


if __name__ == "__main__":
    main()
