"""Maintained geographic hierarchy: World -> Continent -> Country -> Subdivision -> City.

Cities are user-provided free text (manual, opt-in — never precise GPS).
Regions with no users show no activity rather than fabricated data.
Antarctica is listed with an empty country set by design.
"""
from sqlalchemy import func
from sqlalchemy.orm import Session

from .models import User

CONTINENTS = ["Asia", "Africa", "North America", "South America", "Europe", "Oceania", "Antarctica"]

COUNTRIES: dict[str, list[str]] = {
    "Asia": [
        "India", "United Arab Emirates", "Saudi Arabia", "Qatar", "Kuwait", "Singapore",
        "Malaysia", "Bangladesh", "Pakistan", "Nepal", "Sri Lanka", "Japan", "China",
        "South Korea", "Indonesia", "Philippines", "Vietnam", "Thailand", "Turkey", "Israel",
    ],
    "Africa": [
        "Nigeria", "South Africa", "Kenya", "Egypt", "Ghana", "Ethiopia", "Tanzania",
        "Uganda", "Morocco", "Algeria",
    ],
    "North America": ["United States", "Canada", "Mexico", "Jamaica", "Cuba", "Guatemala"],
    "South America": ["Brazil", "Argentina", "Colombia", "Chile", "Peru", "Ecuador", "Venezuela"],
    "Europe": [
        "United Kingdom", "Germany", "France", "Spain", "Italy", "Netherlands", "Poland",
        "Portugal", "Sweden", "Norway", "Denmark", "Ireland", "Ukraine", "Romania", "Greece",
    ],
    "Oceania": ["Australia", "New Zealand", "Fiji", "Papua New Guinea"],
    "Antarctica": [],
}

# Countries that have subdivision (state/province) levels in this dataset.
SUBDIVISIONS: dict[str, list[str]] = {
    "India": [
        "Uttar Pradesh", "Maharashtra", "Karnataka", "Tamil Nadu", "Delhi", "West Bengal",
        "Rajasthan", "Gujarat", "Bihar", "Madhya Pradesh", "Telangana", "Haryana", "Punjab",
        "Kerala", "Odisha", "Assam", "Uttarakhand", "Jharkhand", "Chhattisgarh", "Goa",
    ],
    "United States": [
        "California", "Texas", "New York", "Florida", "Illinois", "Washington", "Georgia",
        "Pennsylvania", "Ohio", "North Carolina", "Michigan", "New Jersey", "Virginia",
    ],
    "United Kingdom": ["England", "Scotland", "Wales", "Northern Ireland"],
    "Canada": ["Ontario", "British Columbia", "Alberta", "Manitoba", "Nova Scotia"],
    "Australia": ["New South Wales", "Victoria", "Queensland", "Western Australia", "South Australia"],
    "Brazil": ["São Paulo", "Rio de Janeiro", "Bahia", "Paraná", "Rio Grande do Sul"],
    "Nigeria": ["Lagos", "Abuja FCT", "Kano", "Rivers", "Oyo"],
    "Germany": ["Bavaria", "Berlin", "Hamburg", "North Rhine-Westphalia", "Saxony"],
    "France": ["Île-de-France", "Auvergne-Rhône-Alpes", "Provence", "Occitanie", "Normandy"],
    "Japan": ["Tokyo", "Osaka", "Hokkaido", "Kyoto", "Aichi"],
    "Indonesia": ["Jakarta", "West Java", "Bali", "East Java", "North Sumatra"],
    "Philippines": ["Metro Manila", "Cebu", "Davao", "Palawan", "Iloilo"],
    "Mexico": ["Mexico City", "Jalisco", "Nuevo León", "Yucatán", "Puebla"],
    "South Africa": ["Gauteng", "Western Cape", "KwaZulu-Natal", "Eastern Cape", "Free State"],
}

COUNTRY_CONTINENT = {c: k for k, v in COUNTRIES.items() for c in v}


def levels_for(country: str | None) -> list[str]:
    """Administrative levels that exist for the given place (handles missing levels)."""
    levels = ["world", "continent"]
    if country:
        levels.append("country")
        if country in SUBDIVISIONS:
            levels.append("subdivision")
        levels.append("city")
    return levels


def geography_tree(db: Session, include_private: bool = False) -> dict:
    """Real, aggregated counts of public learners per node. Empty nodes report zero."""
    q = db.query(
        User.continent, User.country, User.subdivision, User.city,
        func.count(User.id),
    ).filter(User.is_banned.is_(False))
    if not include_private:
        q = q.filter(User.location_public.is_(True), User.continent != "")

    rows = q.group_by(User.continent, User.country, User.subdivision, User.city).all()

    tree: dict = {c: {"learners": 0, "countries": {}} for c in CONTINENTS}
    for continent, country, subdivision, city, n in rows:
        if not continent or continent not in tree:
            continue
        node = tree[continent]
        node["learners"] += n
        if country:
            cnode = node["countries"].setdefault(country, {"learners": 0, "subdivisions": {}})
            cnode["learners"] += n
            if subdivision:
                snode = cnode["subdivisions"].setdefault(subdivision, {"learners": 0, "cities": {}})
                snode["learners"] += n
                if city:
                    snode["cities"].setdefault(city, {"learners": 0})["learners"] += n
    # Fill known-but-empty countries with honest zeros
    for cont, countries in COUNTRIES.items():
        for c in countries:
            tree[cont]["countries"].setdefault(c, {"learners": 0, "subdivisions": {}})
    return tree
