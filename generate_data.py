
import pandas as pd
import random, os
from datetime import datetime, timedelta

random.seed(42)
os.makedirs("data", exist_ok=True)

FIRST_NAMES = ["Rajesh","Priya","Amit","Sneha","Vikram","Anita","Rohit","Kavita",
               "Suresh","Meena","Arjun","Divya","Karan","Neha","Manoj","Pooja",
               "Sanjay","Ritu","Deepak","Shweta","Nikhil","Aarti","Rahul","Swati",
               "Vijay","Nisha","Ajay","Rekha","Sunil","Geeta","Prakash","Seema",
               "Ashok","Lata","Ravi","Sunita","Anil","Kamla","Vinod","Asha"]

LAST_NAMES = ["Sharma","Patel","Kumar","Singh","Gupta","Verma","Reddy","Nair",
              "Iyer","Joshi","Mehta","Shah","Rao","Das","Bose","Chopra",
              "Malhotra","Kapoor","Bhat","Desai"]

OCCUPATIONS = ["IT professional","Teacher","Doctor","Business owner","Engineer",
               "Banker","Govt employee","Freelancer","Sales manager","Consultant"]

LIFE_STAGES = ["New child","Home loan","Marriage","Retirement approaching",
               "Job change","None"]

NOTES_POOL = [
    "Asked about child education planning last call",
    "Wants to discuss with spouse before deciding",
    "Interested in tax saving options",
    "Concerned about premium affordability",
    "Wants guaranteed returns",
    "Asked about critical illness cover",
    "Prefers online claim process",
    "Wants to increase existing cover",
    "Asked about surrender value",
    "Requested callback next month",
    "Comparing with competitor product",
    "Wants annual premium option",
]

LEAD_REASONS = [
    "Wanted to discuss with spouse, follow up",
    "Asked for callback next week",
    "Interested but busy, call later",
    "Needs time to review documents",
]

def generate_customers(n=100):
    rows = []
    for i in range(1, n + 1):
        age = random.randint(25, 58)
        income = random.choice([500000,700000,900000,1200000,1500000,2000000,2500000,3000000])
        married = random.choice(["Married","Single"])
        dependents = random.randint(0, 3) if married == "Married" else 0
        existing_cover = random.choice([0,2500000,5000000,10000000,15000000])
        existing_health = random.choice([0,300000,500000,1000000])
        risk = random.choice(["Conservative","Moderate","Aggressive"])
        active_lead = random.random() < 0.20
        follow_up_days = random.randint(1, 7) if active_lead else 0
        follow_up_date = (datetime.now() + timedelta(days=follow_up_days)).strftime("%Y-%m-%d") if active_lead else ""
        rows.append({
            "customer_id": f"CUST-{i:03d}",
            "name": f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
            "age": age,
            "annual_income": income,
            "marital_status": married,
            "dependents": dependents,
            "existing_life_cover": existing_cover,
            "existing_health_cover": existing_health,
            "occupation": random.choice(OCCUPATIONS),
            "risk_appetite": risk,
            "life_stage_trigger": random.choice(LIFE_STAGES),
            "last_contact_days": random.randint(1, 180),
            "notes": random.choice(NOTES_POOL),
            "active_lead": active_lead,
            "lead_reason": random.choice(LEAD_REASONS) if active_lead else "",
            "follow_up_date": follow_up_date,
            "preferred_language": random.choice(["English","Hinglish"]),
        })
    return pd.DataFrame(rows)

if __name__ == "__main__":
    df = generate_customers(100)
    df.to_csv("data/customers.csv", index=False)
    print(f"Generated {len(df)} customers")
