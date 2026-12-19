
from config import PRIORITY_WEIGHTS, LIFE_STAGE_WEIGHTS, PREFERENCE_TO_FAMILY, FAMILY_TO_PRODUCTS

def compute_priority(customer):
    score = 0.0
    reasons = []
    if customer.get("active_lead"):
        score += PRIORITY_WEIGHTS["active_lead"]
        reasons.append(f"Active lead: {customer.get('lead_reason','follow-up')}")
    ls = customer.get("life_stage_trigger","None")
    ls_score = LIFE_STAGE_WEIGHTS.get(ls, 0)
    if ls_score:
        score += ls_score
        reasons.append(f"Life-stage trigger: {ls}")
    income = customer.get("annual_income", 0)
    existing = customer.get("existing_life_cover", 0)
    recommended = income * 10
    gap = max(recommended - existing, 0)
    if recommended > 0 and gap > 0:
        gap_ratio = min(gap / recommended, 1.0)
        score += gap_ratio * PRIORITY_WEIGHTS["protection_gap"]
        reasons.append(f"Protection gap Rs {gap:,.0f}")
    days = customer.get("last_contact_days", 0)
    if days > 60:
        score += PRIORITY_WEIGHTS["recency"]
        reasons.append(f"No contact in {days} days")
    elif days > 30:
        score += PRIORITY_WEIGHTS["recency"] * 0.6
        reasons.append(f"Last contact {days} days ago")
    note = customer.get("notes","")
    if note:
        score += PRIORITY_WEIGHTS["context_note"]
        reasons.append(f"Note: {note}")
    if income >= 1000000 and customer.get("risk_appetite") in ["Moderate","Aggressive"]:
        score += PRIORITY_WEIGHTS["product_fit"]
        reasons.append("Income + risk appetite fits ULIP/savings")
    return round(min(score, 100), 1), reasons

def recommend_product_for_customer(customer):
    income = customer.get("annual_income", 0)
    risk = customer.get("risk_appetite","Moderate")
    ls = customer.get("life_stage_trigger","None")
    if ls == "New child":
        family = "Child Plans"
    elif ls == "Retirement approaching":
        family = "Retirement / Annuity"
    elif ls == "Home loan":
        family = "Savings / Guaranteed" if risk == "Conservative" else "ULIP"
    elif risk == "Aggressive" and income >= 1500000:
        family = "ULIP"
    elif risk == "Conservative":
        family = "Savings / Guaranteed"
    else:
        family = "Savings / Guaranteed"
    products = FAMILY_TO_PRODUCTS.get(family, [])
    if not products:
        return family, None, "No product in family"
    product_name, diff = products[0]
    return family, product_name, diff

def route_preference(preference_text):
    text = preference_text.lower()
    for keyword, family in PREFERENCE_TO_FAMILY.items():
        if keyword in text:
            return family, keyword
    return None, None
