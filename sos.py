
import os
import pandas as pd
from datetime import datetime
from config import SOS_CATEGORIES

SOS_LOG_PATH = "data/sos_records.csv"

def init_sos_log():
    os.makedirs("data", exist_ok=True)
    try:
        pd.read_csv(SOS_LOG_PATH)
    except FileNotFoundError:
        pd.DataFrame(columns=[
            "sos_id","category_id","timestamp","seller_id","customer_id",
            "product_context","trigger_text","response_shown",
            "next_action","record_type","route_to","status",
        ]).to_csv(SOS_LOG_PATH, index=False)

def handle_sos(category_id, seller_id, customer_id, product_context, trigger_text):
    cat = SOS_CATEGORIES.get(category_id)
    if not cat:
        return None
    sos_id = f"SOS-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    record = {
        "sos_id": sos_id,
        "category_id": category_id,
        "timestamp": datetime.now().isoformat(),
        "seller_id": seller_id,
        "customer_id": customer_id,
        "product_context": product_context,
        "trigger_text": trigger_text,
        "response_shown": cat["what_to_say"],
        "next_action": cat["next_action"],
        "record_type": ",".join(cat["record_types"]),
        "route_to": cat["route_to"],
        "status": "open",
    }
    df = pd.read_csv(SOS_LOG_PATH)
    df = pd.concat([df, pd.DataFrame([record])], ignore_index=True)
    df.to_csv(SOS_LOG_PATH, index=False)
    return {
        "sos_id": sos_id,
        "label": cat["label"],
        "what_to_say": cat["what_to_say"],
        "what_not_to_say": cat["what_not_to_say"],
        "next_action": cat["next_action"],
        "record_types": cat["record_types"],
        "route_to": cat["route_to"],
    }
