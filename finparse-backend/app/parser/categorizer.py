"""Merchant-to-category mapping with fuzzy matching.

Normalizes merchant names and maps them to spending categories.
Uses rapidfuzz for approximate matching when exact lookup fails.
"""

import re
from dataclasses import dataclass

from rapidfuzz import fuzz, process

# Minimum fuzzy match score to accept (0–100)
_FUZZY_THRESHOLD = 80


@dataclass
class Category:
    """A spending category with display metadata.

    Attributes:
        name: Human-readable category name.
        icon: Emoji icon for UI display.
        color: Hex color code for charts/UI.
    """

    name: str
    icon: str
    color: str


# DECISION: Using emoji icons for categories (simpler, universal).
# A custom icon font can be added later for more polish.

# System-default categories
CATEGORIES: dict[str, Category] = {
    "food_delivery": Category("Food & Delivery", "🍕", "#FF6B6B"),
    "groceries": Category("Groceries", "🛒", "#51CF66"),
    "transport": Category("Transport", "🚗", "#339AF0"),
    "entertainment": Category("Entertainment", "🎬", "#CC5DE8"),
    "shopping": Category("Shopping", "🛍️", "#FF922B"),
    "utilities": Category("Utilities", "💡", "#20C997"),
    "fuel": Category("Fuel", "⛽", "#FCC419"),
    "subscriptions": Category("Subscriptions", "📱", "#845EF7"),
    "transfers": Category("Transfers", "↔️", "#868E96"),
    "salary": Category("Salary", "💰", "#40C057"),
    "investments": Category("Investments", "📈", "#15AABF"),
    "medical": Category("Medical", "🏥", "#FA5252"),
    "education": Category("Education", "📚", "#4C6EF5"),
    "travel": Category("Travel", "✈️", "#F06595"),
    "uncategorized": Category("Uncategorized", "❓", "#ADB5BD"),
}

# Merchant name → category key mapping
# Normalized to lowercase for matching
_MERCHANT_CATEGORY_MAP: dict[str, str] = {
    # Food & Delivery
    "swiggy": "food_delivery",
    "zomato": "food_delivery",
    "dominos": "food_delivery",
    "mcdonalds": "food_delivery",
    "burger king": "food_delivery",
    "kfc": "food_delivery",
    "pizza hut": "food_delivery",
    "starbucks": "food_delivery",
    "chai point": "food_delivery",
    "dunzo": "food_delivery",
    "blinkit": "groceries",
    "zepto": "groceries",
    "bigbasket": "groceries",
    "jiomart": "groceries",
    "dmart": "groceries",
    "reliance fresh": "groceries",
    "more supermarket": "groceries",

    # Transport
    "uber": "transport",
    "uber india": "transport",
    "ola": "transport",
    "ola cabs": "transport",
    "rapido": "transport",
    "metro": "transport",
    "irctc": "travel",
    "makemytrip": "travel",
    "goibibo": "travel",
    "yatra": "travel",
    "cleartrip": "travel",

    # Shopping
    "amazon": "shopping",
    "amazon pay": "shopping",
    "flipkart": "shopping",
    "myntra": "shopping",
    "ajio": "shopping",
    "meesho": "shopping",
    "nykaa": "shopping",
    "tata cliq": "shopping",
    "snapdeal": "shopping",
    "croma": "shopping",
    "reliance digital": "shopping",

    # Entertainment
    "netflix": "subscriptions",
    "spotify": "subscriptions",
    "hotstar": "subscriptions",
    "disney": "subscriptions",
    "prime video": "subscriptions",
    "youtube premium": "subscriptions",
    "apple music": "subscriptions",
    "jio cinema": "subscriptions",
    "bookmyshow": "entertainment",
    "pvr": "entertainment",
    "inox": "entertainment",

    # Utilities
    "electricity": "utilities",
    "tata power": "utilities",
    "adani electricity": "utilities",
    "bescom": "utilities",
    "water bill": "utilities",
    "broadband": "utilities",
    "airtel": "utilities",
    "jio": "utilities",
    "vodafone": "utilities",
    "vi": "utilities",
    "bsnl": "utilities",
    "gas bill": "utilities",
    "piped gas": "utilities",
    "indane": "utilities",
    "bharat gas": "utilities",

    # Fuel
    "petrol": "fuel",
    "hp fuel": "fuel",
    "indian oil": "fuel",
    "bharat petroleum": "fuel",
    "bpcl": "fuel",
    "iocl": "fuel",
    "hpcl": "fuel",
    "shell": "fuel",
    "fuel": "fuel",

    # Wallets / Payments
    "phonepe": "transfers",
    "paytm": "transfers",
    "gpay": "transfers",
    "google pay": "transfers",

    # Salary keywords
    "salary": "salary",
    "neft": "transfers",
    "imps": "transfers",
    "rtgs": "transfers",
}


def normalize_merchant(merchant: str) -> str:
    """Normalize a merchant name for matching.

    Strips punctuation, lowercases, and removes extra whitespace.

    Args:
        merchant: Raw merchant name from parsed SMS.

    Returns:
        Normalized merchant string.
    """
    if not merchant:
        return ""
    # Remove special characters except spaces and hyphens
    cleaned = re.sub(r"[^\w\s\-]", "", merchant)
    # Collapse whitespace
    cleaned = re.sub(r"\s+", " ", cleaned).strip().lower()
    return cleaned


def categorize_merchant(merchant: str | None) -> str:
    """Map a merchant name to a category key.

    Strategy:
    1. Exact match on normalized name.
    2. Substring match (merchant contains a known keyword).
    3. Fuzzy match with rapidfuzz (threshold 80).
    4. Default to "uncategorized".

    Args:
        merchant: Raw merchant name, possibly None.

    Returns:
        Category key string (e.g. "food_delivery", "shopping").
    """
    if not merchant:
        return "uncategorized"

    normalized = normalize_merchant(merchant)
    if not normalized:
        return "uncategorized"

    # 1. Exact match
    if normalized in _MERCHANT_CATEGORY_MAP:
        return _MERCHANT_CATEGORY_MAP[normalized]

    # 2. Substring match — check if any known merchant is IN the text
    for known_merchant, category in _MERCHANT_CATEGORY_MAP.items():
        if known_merchant in normalized or normalized in known_merchant:
            return category

    # 3. Fuzzy match
    match_result = process.extractOne(
        normalized,
        _MERCHANT_CATEGORY_MAP.keys(),
        scorer=fuzz.WRatio,
        score_cutoff=_FUZZY_THRESHOLD,
    )
    if match_result is not None:
        matched_key = match_result[0]
        return _MERCHANT_CATEGORY_MAP[matched_key]

    # 4. Default
    return "uncategorized"


def get_category(key: str) -> Category:
    """Get category details by key.

    Args:
        key: Category key (e.g. "food_delivery").

    Returns:
        Category dataclass with name, icon, and color.
    """
    return CATEGORIES.get(key, CATEGORIES["uncategorized"])
