"""
Static util functions to account different appings
"""
from dateutil import parser


def parse_date(val: str) -> str:
    """
    parse_date("2026-01-05") → "2026-01-05"
    parse_date("2026/01/05") → "2026-01-05"
    parse_date("01-05-2026") → "2026-01-05"
    """
    return parser.parse(val, dayfirst=False).strftime("%Y-%m-%d")
      
def strip_to_alnum(input_s: str) -> str:
    """
    Input string to lower and strips to alphanumeric
    NYC-001 -> nyc001
    """
    is_l = input_s.lower()
    return ''.join(c for c in is_l if c.isalnum())

def strip_dollar(val: str) -> str:
    """Remove dollar signs and surrounding whitespace."""
    return val.replace("$", "").strip()


def enrich_with_store(row: dict, mappings: dict) -> dict:
    """Lookup store_code in mappings and merge store_id, store_name, timezone into row."""
    key = strip_to_alnum(row.get("store_code", ""))
    match = mappings.get(key)
    if match:
        row["store_id"] = match["store_id"]
        row["store_name"] = match["store_name"]
        row["timezone"] = match["timezone"]
    return row