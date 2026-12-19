
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from scorers import compute_priority, recommend_product_for_customer, route_preference
from rag import SalesRAG
from sos import init_sos_log, handle_sos
from config import SOS_CATEGORIES, FAMILY_TO_PRODUCTS, PRODUCTS_WITH_PDF

st.set_page_config(page_title="Axis Max Sales Assistant", layout="wide")
init_sos_log()

@st.cache_resource
def load_data():
    return pd.read_csv("data/customers.csv")

@st.cache_resource
def load_rag():
    return SalesRAG()

df = load_data()
rag = load_rag()

st.sidebar.title("Axis Max Sales Assistant")
mode = st.sidebar.radio("Mode", ["Pre-Meeting","In-Meeting","SOS","Quick Lookup"])
seller_id = st.sidebar.text_input("Seller ID", value="SELL-001")

# Tweak 8: Demo script in sidebar
st.sidebar.divider()
with st.sidebar.expander("Demo script"):
    st.markdown("""
    1. **Pre-Meeting** - see top 15 ranked customers + plan summary
    2. Click **Generate Pitch** -> 100-word cited pitch
    3. **In-Meeting** -> Not interested -> "mehnga hai" -> cited objection
    4. **In-Meeting** -> Partial -> "savings chahiye" -> family options
    5. **In-Meeting** -> Interested -> "waiting period critical illness"
    6. **SOS** -> SOS-01 -> 4-part response + auto-log
    7. **Quick Lookup** -> "grace period" -> answer with source
    """)

if mode == "Pre-Meeting":
    st.header("Today's Priority List (Top 50)")
    scored = []
    for _, row in df.iterrows():
        c = row.to_dict()
        score, reasons = compute_priority(c)
        family, product, diff = recommend_product_for_customer(c)
        scored.append({**c, "score": score, "reasons": reasons,
                       "family": family, "product": product, "diff": diff})
    ranked = sorted(scored, key=lambda x: x["score"], reverse=True)[:50]

    # Tweak 3: Plan My Day summary
    active_leads = [c for c in ranked if c["active_lead"]]
    high_priority = [c for c in ranked if c["score"] >= 60 and not c["active_lead"]]
    st.info(f"**Today's plan:** {len(active_leads)} active leads to follow up, "
            f"{len(high_priority)} high-priority new conversations, "
            f"{len(ranked)} total in the list.")

    for c in ranked[:15]:
        badge = "ACTIVE LEAD" if c["active_lead"] else ""
        st.markdown(f"### {c['name']} - Score: {c['score']} {badge}")
        col1, col2 = st.columns([2,1])
        with col1:
            st.write("**Reasons:** " + "; ".join(c["reasons"][:3]))
            st.write(f"**Age:** {c['age']} | **Income:** Rs {c['annual_income']:,} | Cover: Rs {c['existing_life_cover']:,}")
            st.write(f"**Recommended:** {c['product']} ({c['family']})")
            # Tweak 7: honest coverage warning
            if c["product"] not in PRODUCTS_WITH_PDF:
                st.caption("Brochure not yet ingested for this product - pitch may cite related product.")
            if c["active_lead"]:
                st.write(f"**Follow-up:** {c['follow_up_date']} - {c['lead_reason']}")
        with col2:
            if st.button("Generate Pitch", key=f"btn_pitch_{c['customer_id']}"):
                with st.spinner("Generating pitch..."):
                    retrieved = rag.retrieve(f"{c['product']} {c['life_stage_trigger']} {c['notes']}")
                    pitch = rag.generate_pitch(c, c["product"], c["diff"], retrieved)
                    st.session_state[f"pitch_text_{c['customer_id']}"] = pitch
                    st.session_state[f"pitch_src_{c['customer_id']}"] = retrieved
        if f"pitch_text_{c['customer_id']}" in st.session_state:
            st.info(st.session_state[f"pitch_text_{c['customer_id']}"])
            # Tweak 4: show source pages under pitch
            srcs_ret = st.session_state.get(f"pitch_src_{c['customer_id']}", [])
            if srcs_ret:
                srcs = ", ".join(set(
                    f"{doc.metadata.get('source_file','?')} p.{doc.metadata.get('page','?')}"
                    for doc, _ in srcs_ret[:2]
                ))
                st.caption(f"Sources: {srcs}")
        st.divider()

elif mode == "In-Meeting":
    st.header("In-Meeting Assistant")
    customer_options = df.apply(lambda r: f"{r['customer_id']} - {r['name']}", axis=1).tolist()
    selected_label = st.selectbox("Select Customer", customer_options)
    customer_id = selected_label.split(" - ")[0]
    customer = df[df["customer_id"] == customer_id].iloc[0].to_dict()
    st.write(f"**Customer:** {customer['name']} | Age {customer['age']} | Income Rs {customer['annual_income']:,} | Note: {customer['notes']}")
    st.subheader("Customer Response")
    response_type = st.radio("What did the customer say?",
        ["Not interested","Partial / preference mismatch","Interested in same product"])

    if response_type == "Not interested":
        reason = st.text_input("Reason (e.g., mehnga hai, already covered)", key="objection_reason")
        if st.button("Handle Objection"):
            with st.spinner("Finding response..."):
                # Tweak 1: anchor query to product name
                family, product, diff = recommend_product_for_customer(customer)
                retrieved = rag.retrieve(f"{product} affordability premium tax benefit {reason}")
                if retrieved:
                    ans, _ = rag.answer(f"{product} objection: customer says {reason}. How to respond?")
                    if ans: st.markdown(ans)
                    else: st.warning("Cannot verify from brochure. Use SOS-01 (Info gap).")
                else:
                    st.warning("No brochure context. Use SOS-01 (Info gap).")
        st.subheader("Active Lead")
        # Tweak 6: persist active lead to CSV
        if st.button("Mark as Active Lead (interested but no time)"):
            df.loc[df["customer_id"] == customer_id, "active_lead"] = True
            df.loc[df["customer_id"] == customer_id, "lead_reason"] = "Marked during meeting"
            df.loc[df["customer_id"] == customer_id, "follow_up_date"] = (
                datetime.now() + timedelta(days=5)
            ).strftime("%Y-%m-%d")
            df.to_csv("data/customers.csv", index=False)
            st.success(f"{customer['name']} marked as active lead. Follow-up +5 days. "
                       f"Will appear at top of tomorrow's priority list.")
            st.cache_resource.clear()

    elif response_type == "Partial / preference mismatch":
        pref = st.text_input("Customer preference (Hinglish ok, e.g., savings chahiye)", key="pref_input")
        if st.button("Route Preference"):
            family, keyword = route_preference(pref)
            if family:
                st.success(f"Preference '{keyword}' -> **{family}**")
                products = FAMILY_TO_PRODUCTS.get(family, [])
                if products:
                    st.write("### Options in this family")
                    for name, diff in products[:3]:
                        st.write(f"- **{name}** - {diff}")
                    with st.spinner("Generating alternate pitch..."):
                        retrieved = rag.retrieve(f"{products[0][0]} {pref}")
                        pitch = rag.generate_pitch(customer, products[0][0], products[0][1], retrieved)
                        st.info(pitch)
                else:
                    st.warning("No products in family -> triggers SOS-02")
            else:
                st.error("No family match -> triggers SOS-02 (product gap).")
                st.info("Try keywords like: savings, returns, guaranteed, ULIP, market, monthly income, child, education, retirement, pension, annuity, health, critical illness.")

    else:
        st.success("Customer interested - full RAG support enabled")
        question = st.text_input("Ask a product question")
        if st.button("Ask"):
            with st.spinner("Searching brochure..."):
                ans, retrieved = rag.answer(question)
                if ans: st.markdown(ans)
                else: st.warning("Not in brochure -> use SOS-01 (Info gap)")

elif mode == "SOS":
    st.header("SOS - Fallback")
    cat_id = st.selectbox("Select SOS category", list(SOS_CATEGORIES.keys()),
        format_func=lambda x: f"{x}: {SOS_CATEGORIES[x]['label']}")
    customer_id = st.selectbox("Customer", df["customer_id"].tolist())
    product_ctx = st.text_input("Product in focus", value="Smart Term Plan Plus")
    trigger_text = st.text_input("What did the customer ask?")
    if st.button("Trigger SOS"):
        result = handle_sos(cat_id, seller_id, customer_id, product_ctx, trigger_text)
        st.error(f"**{result['sos_id']} - {result['label']}**")
        st.markdown(f"**WHAT TO SAY:**\n\n> {result['what_to_say']}")
        st.markdown(f"**WHAT NOT TO SAY:**\n\n> {result['what_not_to_say']}")
        st.markdown(f"**NEXT ACTION:**\n\n> {result['next_action']}")
        st.success(f"Auto-logged. Record types: {', '.join(result['record_types'])} | Routed to: {result['route_to']}")
    st.subheader("SOS Log (latest 10)")
    try:
        log = pd.read_csv("data/sos_records.csv").tail(10)
        st.dataframe(log)
    except Exception:
        st.write("No records yet.")

elif mode == "Quick Lookup":
    st.header("Quick Lookup (Product-Locked PDF Search)")
    product_ctx = st.text_input("Active product", value="Smart Term Plan Plus")
    query = st.text_input("Search within this product's brochure")
    if st.button("Search"):
        with st.spinner("Searching..."):
            # Tweak 5: lock scope to product
            scoped_query = f"{product_ctx} {query}" if product_ctx else query
            ans, retrieved = rag.answer(scoped_query)
            if ans:
                st.markdown(ans)
                with st.expander("Retrieved sources"):
                    for doc, score in retrieved:
                        st.write(f"- {doc.metadata.get('source_file')} p.{doc.metadata.get('page')} (score {score:.2f})")
            else:
                st.warning("Not found in brochure -> SOS-01 (Info gap)")
