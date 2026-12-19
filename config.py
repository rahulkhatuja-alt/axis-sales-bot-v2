
PRIORITY_WEIGHTS = {
    "active_lead": 30, "life_stage": 25, "protection_gap": 20,
    "recency": 15, "context_note": 10, "product_fit": 5,
}

LIFE_STAGE_WEIGHTS = {
    "New child": 25, "Home loan": 20, "Marriage": 18,
    "Retirement approaching": 20, "Job change": 12, "None": 0,
}

PREFERENCE_TO_FAMILY = {
    "savings": "Savings / Guaranteed",
    "saving": "Savings / Guaranteed",
    "returns": "Savings / Guaranteed",
    "return": "Savings / Guaranteed",
    "guaranteed": "Savings / Guaranteed",
    "fixed": "Guaranteed Savings",
    "paisa": "Savings / Guaranteed",
    "paise": "Savings / Guaranteed",
    "invest": "Savings / Guaranteed",
    "investment": "Savings / Guaranteed",
    "ulip": "ULIP",
    "market": "ULIP",
    "market-linked": "ULIP",
    "market linked": "ULIP",
    "equity": "ULIP",
    "fund": "ULIP",
    "mutual": "ULIP",
    "monthly income": "Monthly Income",
    "monthly": "Monthly Income",
    "regular income": "Monthly Income",
    "regular paisa": "Monthly Income",
    "har mahina": "Monthly Income",
    "child": "Child Plans",
    "children": "Child Plans",
    "bacche": "Child Plans",
    "baccha": "Child Plans",
    "education": "Child Plans",
    "padhai": "Child Plans",
    "school": "Child Plans",
    "college": "Child Plans",
    "retirement": "Retirement / Annuity",
    "retire": "Retirement / Annuity",
    "pension": "Retirement / Annuity",
    "annuity": "Retirement / Annuity",
    "budhapa": "Retirement / Annuity",
    "health": "Health / Rider",
    "medical": "Health / Rider",
    "critical illness": "Health / Rider",
    "illness": "Health / Rider",
    "hospital": "Health / Rider",
    "bimari": "Health / Rider",
}

FAMILY_TO_PRODUCTS = {
    "Savings / Guaranteed": [
        ("Smart Wealth Plan", "Guaranteed maturity benefit + death benefit"),
        ("Savings Advantage Plan", "Guaranteed monthly income + maturity benefit"),
        ("Smart Fixed-Return Digital Plan", "Locked-in guaranteed returns, 5-yr maturity"),
    ],
    "Guaranteed Savings": [
        ("Smart Fixed-Return Digital Plan", "Locked-in guaranteed returns"),
        ("Smart Wealth Advantage Guarantee", "Guaranteed additions + maturity"),
    ],
    "ULIP": [
        ("Fast Track Super", "Market-linked returns with life cover"),
        ("Platinum Wealth", "Wealth creation with protection"),
        ("Flexi Wealth Plus", "Flexible fund options"),
    ],
    "Monthly Income": [
        ("Monthly Income Advantage Plan", "Guaranteed monthly income"),
        ("Savings Advantage Plan", "Monthly income + maturity"),
    ],
    "Child Plans": [
        ("Shiksha Plus Super Plan", "Child education corpus with protection"),
    ],
    "Retirement / Annuity": [
        ("Guaranteed Lifetime Income", "Lifetime guaranteed income"),
        ("Smart Wealth Annuity", "Deferred annuity with wealth creation"),
        ("Saral Pension", "Simple immediate annuity"),
    ],
    "Health / Rider": [
        ("Secure Earnings & Wellness", "Health + savings combo"),
        ("Critical Illness Rider", "Covers 64 critical illnesses"),
    ],
}

# Products that have PDFs ingested (used for honest coverage display)
PRODUCTS_WITH_PDF = {
    "Smart Term Plan Plus",
    "Smart Secure Plus Plan",
    "Guaranteed Lifetime Income",
    "Savings Advantage Plan",
    "Shiksha Plus Super Plan",
    "Fast Track Super",
    "Forever Young Pension",
    "Platinum Wealth",
    "Saral Pension",
}

SOS_CATEGORIES = {
    "SOS-01": {
        "label": "Info not in brochure",
        "what_to_say": "Sir, is detail ke liye main product team se confirm karke aapko 3 working days mein batata hoon.",
        "what_not_to_say": "Do not quote any number, percentage, or clause not in the brochure. Do not estimate.",
        "next_action": "Forward lead created. Follow-up +3 working days. Product team notified.",
        "record_types": ["forward_lead", "info_gap"],
        "route_to": "seller_followup+product_team",
    },
    "SOS-02": {
        "label": "Product we don't sell / no family match",
        "what_to_say": "Sir, yeh product hum currently offer nahi karte. Main aapki interest product team tak pahuncha deta hoon.",
        "what_not_to_say": "Do not promise a launch date. Do not suggest a near-substitute without customer consent.",
        "next_action": "Feedback + forward lead logged. Product team notified.",
        "record_types": ["product_gap", "forward_lead"],
        "route_to": "product_team+sales_head",
    },
    "SOS-03": {
        "label": "Competitor question",
        "what_to_say": "Main sirf Axis Max Life products ke baare mein baat kar sakta hoon. Chaliye main aapko hamare plan ki features dikhata hoon.",
        "what_not_to_say": "Do not compare, criticise, or name competitor products.",
        "next_action": "Redirect to brochure-backed features. Log competitor query for enablement.",
        "record_types": ["competitor_query"],
        "route_to": "sales_enablement",
    },
    "SOS-04": {
        "label": "Guaranteed returns on market-linked product",
        "what_to_say": "ULIP returns market-linked hote hain, guaranteed nahi. Brochure mein historical fund performance diya hai.",
        "what_not_to_say": "Do not promise, hint, or imply guaranteed returns.",
        "next_action": "Share brochure page. Log compliance flag.",
        "record_types": ["compliance_risk"],
        "route_to": "compliance_team",
    },
    "SOS-05": {
        "label": "Conversation stalled",
        "what_to_say": "Acknowledge, ask a clarifying question, offer one brochure-backed fact, propose next step.",
        "what_not_to_say": "Do not push repeatedly. Do not invent urgency.",
        "next_action": "Log stalled conversation for coaching review.",
        "record_types": ["stalled_conversation"],
        "route_to": "seller_coaching",
    },
    "SOS-06": {
        "label": "Objection not in library",
        "what_to_say": "Acknowledge the concern. Ask for the exact wording. Offer one brochure-backed fact.",
        "what_not_to_say": "Do not fabricate policy terms.",
        "next_action": "Log objection gap for training library update.",
        "record_types": ["objection_gap"],
        "route_to": "sales_enablement",
    },
    "SOS-07": {
        "label": "Feature/rider not available",
        "what_to_say": "Sir, yeh feature current offering mein nahi hai. Main aapki request product team tak pahuncha deta hoon.",
        "what_not_to_say": "Do not promise availability. Do not improvise a workaround.",
        "next_action": "Feature request logged. Forward lead created.",
        "record_types": ["feature_gap", "forward_lead"],
        "route_to": "product_team",
    },
}

PRODUCTS_WITH_PDF = {
    "Smart Term Plan Plus",
    "Smart Secure Plus Plan",
    "Guaranteed Lifetime Income",
    "Savings Advantage Plan",
    "Shiksha Plus Super Plan",
    "Fast Track Super",
    "Forever Young Pension",
    "Platinum Wealth",
    "Saral Pension",
}
