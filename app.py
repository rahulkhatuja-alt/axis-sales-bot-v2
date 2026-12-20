import torch
torch.classes.__path__ = []
import os
os.environ["STREAMLIT_SERVER_ENABLE_FILE_WATCHER"] = "false"
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from scorers import compute_priority, recommend_product_for_customer, route_preference
from rag import SalesRAG
from sos import init_sos_log, handle_sos
from config import SOS_CATEGORIES, FAMILY_TO_PRODUCTS, PRODUCTS_WITH_PDF

st.set_page_config(
    page_title="Axis Max Sales Assistant",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Custom CSS ----------
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1f4e79;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1rem;
        color: #6c757d;
        margin-bottom: 1.5rem;
    }
    .customer-card {
        background: #ffffff;
        border: 1px solid #e0e0e0;
        border-radius: 12px;
        padding: 1.2rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.04);
    }
    .active-lead-badge {
        background: #0d6efd;
        color: white;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .score-high { color: #198754; font-weight: 700; }
    .score-mid { color: #fd7e14; font-weight: 700; }
    .score-low { color: #6c757d; font-weight: 700; }
    .stButton button {
        border-radius: 8px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

init_sos_log()

@st.cache_resource
def load_data():
    return pd.read_csv("data/customers.csv")

@st.cache_resource
def load_rag():
    return SalesRAG()

df = load_data()
rag = load_rag()

# ---------- Sidebar ----------
st.sidebar.markdown("## 🛡️ Axis Max Sales Assistant")
st.sidebar.caption("AI-powered planning for life insurance sellers")
st.sidebar.caption("v2.0 · RAG-grounded · Citation-first")

mode = st.sidebar.radio(
    "Navigate",
    ["📋 Pre-Meeting", "👥 All Customers", "🗣️ In-Meeting", "🆘 SOS", "🔍 Quick Lookup", "💬 Ask Anything"],
)

seller_id = st.sidebar.text_input("Seller ID", value="SELL-001")

st.sidebar.divider()
with st.sidebar.expander("📖 Demo script"):
    st.markdown("""
    1. **Pre-Meeting** — top customers + plan summary
    2. **All Customers** — search, filter, export
    3. **In-Meeting** — 3 branches (objection / preference / product Q&A)
    4. **SOS** — 7 fallback categories + auto-log
    5. **Quick Lookup** — product-scoped PDF search
    6. **Ask Anything** — free-text RAG chat
    """)

# ---------- Pre-Meeting ----------
if mode == "📋 Pre-Meeting":
    st.markdown('<div class="main-header">Today\'s Priority Plan</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Ranked by active leads, life-stage triggers, protection gap, and recency</div>', unsafe_allow_html=True)

    scored = []
    for _, row in df.iterrows():
        c = row.to_dict()
        score, reasons = compute_priority(c)
        family, product, diff = recommend_product_for_customer(c)
        scored.append({**c, "score": score, "reasons": reasons,
                       "family": family, "product": product, "diff": diff})
    ranked = sorted(scored, key=lambda x: x["score"], reverse=True)[:50]

    active_leads = [c for c in ranked if c["active_lead"]]
    high_priority = [c for c in ranked if c["score"] >= 60 and not c["active_lead"]]
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total in list", len(ranked))
    col2.metric("Active leads", len(active_leads))
    col3.metric("High priority", len(high_priority))
    col4.metric("Avg score", f"{sum(c['score'] for c in ranked)/len(ranked):.1f}")

    st.info(f"**Today's plan:** {len(active_leads)} active leads to follow up, "
            f"{len(high_priority)} high-priority new conversations.")
    st.caption("💡 **Tip:** Use **All Customers** for filters and search, **In-Meeting** for live objection support, and **Ask Anything** for free-text product questions.")
    plan_df = pd.DataFrame([{
        "Customer ID": c["customer_id"], "Name": c["name"], "Score": c["score"],
        "Reasons": "; ".join(c["reasons"][:3]), "Recommended Product": c["product"],
        "Family": c["family"], "Active Lead": c["active_lead"],
    } for c in ranked])
    st.download_button(
        "⬇️ Download today's plan (CSV)",
        plan_df.to_csv(index=False).encode("utf-8"),
        "today_plan.csv", "text/csv",
    )
    st.divider()

    for c in ranked[:20]:
        badge = '<span class="active-lead-badge">ACTIVE LEAD</span>' if c["active_lead"] else ""
        score_class = "score-high" if c["score"] >= 70 else "score-mid" if c["score"] >= 45 else "score-low"
        st.markdown('<div class="customer-card">', unsafe_allow_html=True)
        score_emoji = "🔥" if c["score"] >= 80 else "⚡" if c["score"] >= 60 else "📌"
        st.markdown(f"### {score_emoji} {c['name']} {badge} <span class='{score_class}'>Score: {c['score']}</span>", unsafe_allow_html=True)
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown("**Why this customer today:**")
            for r in c["reasons"][:3]:
                st.markdown(f"- {r}")
            st.write(f"**Age:** {c['age']} | **Income:** ₹{c['annual_income']:,} | **Cover:** ₹{c['existing_life_cover']:,} | **Last contact:** {c['last_contact_days']}d ago")
            st.write(f"**Recommended:** {c['product']} ({c['family']})")
            if c["product"] not in PRODUCTS_WITH_PDF:
                st.caption("⚠️ Brochure not yet ingested for this product — pitch may cite related product.")
            if c["active_lead"]:
                st.caption(f"💡 **Next:** Follow up — {c['lead_reason']}")
            if c["last_contact_days"] > 14 and not c["active_lead"]:
                st.caption("📞 **Follow-up overdue:** Past 14 days - Contact!")
            elif c["last_contact_days"] > 7:
                st.caption("📅 **Follow-up due:** Past 7 days - Touchpoint!!")
            elif c["life_stage_trigger"] == "New child":
                st.caption("💡 **Next:** Child education planning discuss karo — Shiksha Plus Super")
            elif c["existing_life_cover"] == 0:
                st.caption("💡 **Next:** Protection gap urgent hai — term plan se start karo")
            elif c["last_contact_days"] > 90:
                st.caption("💡 **Next:** Relationship refresh — policy review meeting propose karo")
        with col2:
            if st.button("Generate Pitch", key=f"btn_pitch_{c['customer_id']}"):
                with st.spinner("Generating pitch..."):
                    retrieved = rag.retrieve(f"{c['product']} {c['life_stage_trigger']} {c['notes']}")
                    pitch = rag.generate_pitch(c, c["product"], c["diff"], retrieved)
                    st.session_state[f"pitch_text_{c['customer_id']}"] = pitch
                    st.session_state[f"pitch_src_{c['customer_id']}"] = retrieved
        if f"pitch_text_{c['customer_id']}" in st.session_state:
            pitch_raw = st.session_state[f"pitch_text_{c['customer_id']}"]
            tab_en, tab_hi = st.tabs(["🇬🇧 English", "🇮🇳 Hinglish"])
            with tab_en:
                st.text_area(
                    "English pitch (edit before meeting)",
                    value=pitch_raw.split("**Hinglish:**")[0].replace("**English:**", "").strip()
                    if "**English:**" in pitch_raw else pitch_raw,
                    key=f"edit_en_{c['customer_id']}",
                    height=150,
                )
            with tab_hi:
                st.text_area(
                    "Hinglish pitch (edit before meeting)",
                    value=pitch_raw.split("**Hinglish:**")[-1].strip()
                    if "**Hinglish:**" in pitch_raw else pitch_raw,
                    key=f"edit_hi_{c['customer_id']}",
                    height=150,
                )
            srcs_ret = st.session_state.get(f"pitch_src_{c['customer_id']}", [])
            if srcs_ret:
                srcs = ", ".join(set(
                    f"{doc.metadata.get('source_file','?')} p.{doc.metadata.get('page','?')}"
                    for doc, _ in srcs_ret[:2]
                ))
                st.caption(f"📚 Sources: {srcs}")
# ---------- All Customers ----------
elif mode == "👥 All Customers":
    st.markdown('<div class="main-header">All Customers</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Search, filter, and inspect any customer profile</div>', unsafe_allow_html=True)
    st.caption("💬 **Hybrid tip:** For structured search, use **Quick Lookup**. For free-text, ask here. For customer-specific pitch, use **Pre-Meeting** or **In-Meeting**.")
    st.caption("🔍 **Hybrid view:** Filter by lead status, life stage, risk appetite, or lead status. Click any row's customer in the detail section below for a full profile and pitch.")
    scored = []
    for _, row in df.iterrows():
        c = row.to_dict()
        score, reasons = compute_priority(c)
        family, product, diff = recommend_product_for_customer(c)
        scored.append({**c, "score": score, "reasons": reasons,
                       "family": family, "product": product, "diff": diff})
    all_df = pd.DataFrame(scored)
    all_df["cross_sell_opp"] = all_df.apply(lambda r: (
        "🏥 Health cover missing" if r["existing_health_cover"] == 0
        else "🛡️ Life cover missing" if r["existing_life_cover"] == 0
        else "👨‍👩‍👧 Family cover gap" if r["dependents"] > 0 and r["existing_life_cover"] < r["annual_income"] * 5
        else ""
    ), axis=1)
    all_df["lead_status"] = all_df["score"].apply(
        lambda s: "🔥 Hot" if s >= 80 else "⚡ Warm" if s >= 60 else "❄️ Cold"
    )

    col1, col2, col3, col4, col5 = st.columns(5)
    search = col1.text_input("🔍 Search name or ID")
    lead_filter = col2.selectbox("Active lead", ["All", "Active leads only", "Non-active only"])
    raw_stage = all_df["life_stage_trigger"].unique().tolist()
    clean_stage = sorted(set(
        ", ".join(v) if isinstance(v, list) else str(v) for v in raw_stage
    ))
    stage_filter = col3.selectbox("Life stage", ["All"] + clean_stage)
    
    raw_risk = all_df["risk_appetite"].unique().tolist()
    clean_risk = sorted(set(
        ", ".join(v) if isinstance(v, list) else str(v) for v in raw_risk
    ))
    risk_filter = col4.selectbox("Risk appetite", ["All"] + clean_risk)
    status_filter = col5.selectbox("Lead status", ["All", "🔥 Hot", "⚡ Warm", "❄️ Cold"])

    filtered = all_df.copy()
    if search:
        filtered = filtered[filtered["name"].str.contains(search, case=False) | filtered["customer_id"].str.contains(search, case=False)]
    if lead_filter == "Active leads only":
        filtered = filtered[filtered["active_lead"] == True]
    elif lead_filter == "Non-active only":
        filtered = filtered[filtered["active_lead"] == False]
    if stage_filter != "All":
        filtered = filtered[filtered["life_stage_trigger"] == stage_filter]
    if risk_filter != "All":
        filtered = filtered[filtered["risk_appetite"] == risk_filter]
    if status_filter != "All":
        filtered = filtered[filtered["lead_status"] == status_filter]

    st.write(f"**{len(filtered)} customers match your filters**")

    display_cols = ["customer_id", "name", "score", "lead_status", "cross_sell_opp", "product", "active_lead"]

    st.dataframe(
    filtered[display_cols].sort_values("score", ascending=False),
    hide_index=True,
)

    st.download_button(
        "⬇️ Download filtered list (CSV)",
        filtered.to_csv(index=False).encode("utf-8"),
        "customers_filtered.csv", "text/csv",
    )

    st.divider()
    st.subheader("Customer detail")
    cust_options = filtered.apply(lambda r: f"{r['customer_id']} - {r['name']}", axis=1).tolist()
    if cust_options:
        selected = st.selectbox("Select customer to inspect", cust_options, key="all_cust_select")
        cid = selected.split(" - ")[0]
        c = all_df[all_df["customer_id"] == cid].iloc[0].to_dict()
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**Name:** {c['name']}")
            st.write(f"**Age:** {c['age']} | **Income:** ₹{c['annual_income']:,}")
            st.write(f"**Marital status:** {c['marital_status']} | **Dependents:** {c['dependents']}")
            st.write(f"**Occupation:** {c['occupation']}")
            st.write(f"**Existing cover:** ₹{c['existing_life_cover']:,}")
            st.write(f"**Health cover:** ₹{c['existing_health_cover']:,}")
        with col2:
            st.write(f"**Score:** {c['score']}")
            st.write("**Reasons:** " + "; ".join(c["reasons"]))
            st.write(f"**Life stage:** {c['life_stage_trigger']}")
            st.write(f"**Risk appetite:** {c['risk_appetite']}")
            st.write(f"**Recommended:** {c['product']} ({c['family']})")
            st.write(f"**Notes:** {c['notes']}")
        if st.button("Generate Pitch for this customer"):
            with st.spinner("Generating pitch..."):
                retrieved = rag.retrieve(f"{c['product']} {c['life_stage_trigger']} {c['notes']}")
                pitch = rag.generate_pitch(c, c["product"], c["diff"], retrieved)
                st.info(pitch)
                if retrieved:
                    srcs = ", ".join(set(
                        f"{doc.metadata.get('source_file','?')} p.{doc.metadata.get('page','?')}"
                        for doc, _ in retrieved[:2]
                    ))
                    st.caption(f"📚 Sources: {srcs}")

# ---------- In-Meeting ----------
elif mode == "🗣️ In-Meeting":
    st.markdown('<div class="main-header">In-Meeting Assistant</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Interactive help during a customer conversation</div>', unsafe_allow_html=True)

    customer_options = df.apply(lambda r: f"{r['customer_id']} - {r['name']}", axis=1).tolist()
    selected_label = st.selectbox("Select Customer", customer_options)
    customer_id = selected_label.split(" - ")[0]
    customer = df[df["customer_id"] == customer_id].iloc[0].to_dict()

    col1, col2, col3 = st.columns(3)
    col1.metric("Age", customer["age"])
    col2.metric("Income", f"₹{customer['annual_income']:,}")
    col3.metric("Existing cover", f"₹{customer['existing_life_cover']:,}")
    st.write(f"**Note:** {customer['notes']}")

    st.subheader("Customer Response")
    response_type = st.radio(
        "What did the customer say?",
        ["Not interested", "Partial / preference mismatch", "Interested in same product"],
    )

    if response_type == "Not interested":
        reason = st.text_input("Reason (e.g., mehnga hai, already covered)", key="objection_reason")
        with st.expander("📚 Common objections — quick scripts"):
            st.markdown("""
            **1. "I don't get my money back"**
            > "You're right — term plans don't return premiums because they're pure protection. Plans that return money charge for it inside the premium. That's why a large cover costs so little here."

            **2. "I'm too young, I'll buy later"**
            > "Premium depends on age. What costs X today will cost 30-40% more in 5 years. And until then, your family stays unprotected."

            **3. "My employer already covers me"**
            > "Employer cover ends the day the job ends. And it's not sized to your family's actual need. Treat it as a supplement, not a substitute."
            """)
        if st.button("Handle Objection"):
            with st.spinner("Finding response..."):
                family, product, diff = recommend_product_for_customer(customer)
                retrieved = rag.retrieve(f"{product} affordability premium tax benefit {reason}")
                if retrieved:
                    ans, _ = rag.answer(f"{product} objection: customer says {reason}. How to respond?")
                    if ans:
                        st.markdown(ans)
                    else:
                        st.warning("Cannot verify from brochure. Use SOS-01 (Info gap).")
                else:
                    st.warning("No brochure context. Use SOS-01 (Info gap).")
                    st.caption("⚠️ **Compliance reminder:** Never guarantee claim payout or misstate coverage. Stick to brochure-backed facts only.")
        if st.button("Mark as Active Lead (interested but no time)"):
            df.loc[df["customer_id"] == customer_id, "active_lead"] = True
            df.loc[df["customer_id"] == customer_id, "lead_reason"] = "Marked during meeting"
            df.loc[df["customer_id"] == customer_id, "follow_up_date"] = (
                datetime.now() + timedelta(days=5)
            ).strftime("%Y-%m-%d")
            df.to_csv("data/customers.csv", index=False)
            st.success(f"{customer['name']} marked as active lead. Follow-up +5 days.")
            st.cache_resource.clear()

    elif response_type == "Partial / preference mismatch":
        pref = st.text_input("Customer preference (Hinglish ok, e.g., savings chahiye)", key="pref_input")
        if st.button("Route Preference"):
            family, keyword = route_preference(pref)
            if family:
                st.success(f"Preference '{keyword}' → **{family}**")
                products = FAMILY_TO_PRODUCTS.get(family, [])
                if products:
                    st.write("### Options in this family")
                    for name, diff in products[:3]:
                        st.write(f"- **{name}** — {diff}")
                    with st.spinner("Generating alternate pitch..."):
                        retrieved = rag.retrieve(f"{products[0][0]} {pref}")
                        pitch = rag.generate_pitch(customer, products[0][0], products[0][1], retrieved)
                        st.info(pitch)
                else:
                    st.warning("No products in family → triggers SOS-02")
            else:
                st.error("No family match → triggers SOS-02 (product gap).")
                st.info("Try keywords: savings, returns, guaranteed, ULIP, market, monthly income, child, education, retirement, pension, annuity, health, critical illness.")

    else:
        st.success("Customer interested — full RAG support enabled")
        question = st.text_input("Ask a product question")
        if st.button("Ask"):
            with st.spinner("Searching brochure..."):
                ans, retrieved = rag.answer(question)
                if ans:
                    st.markdown(ans)
                else:
                    st.warning("Not in brochure → use SOS-01 (Info gap)")
                    st.caption("⚠️ **Compliance reminder:** Quote only what the brochure states. For anything unverified, use SOS-01.")
        st.divider()
    st.subheader("📝 Meeting Notes")
    notes = st.text_area("What was discussed? (optional)", key="meeting_notes")
    outcome = st.selectbox("Meeting outcome", [
        "Interested — follow up",
        "Not interested — closed",
        "Active lead — callback scheduled",
        "Proposal sent",
        "Sale closed",
    ])
    if st.button("Save Notes"):
        notes_df = pd.DataFrame([{
            "customer_id": customer_id,
            "timestamp": datetime.now().isoformat(),
            "notes": notes,
            "outcome": outcome,
        }])
        try:
            existing = pd.read_csv("data/meeting_notes.csv")
            pd.concat([existing, notes_df]).to_csv("data/meeting_notes.csv", index=False)
        except FileNotFoundError:
            notes_df.to_csv("data/meeting_notes.csv", index=False)
        st.success("Notes saved")


# ---------- SOS ----------
elif mode == "🆘 SOS":
    st.markdown('<div class="main-header">SOS — Fallback</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Fixed fallback responses </div>', unsafe_allow_html=True)

    cat_id = st.selectbox(
        "Select SOS category",
        list(SOS_CATEGORIES.keys()),
        format_func=lambda x: f"{x}: {SOS_CATEGORIES[x]['label']}",
    )
    customer_options = df.apply(lambda r: f"{r['customer_id']} - {r['name']}", axis=1).tolist()
    selected_label = st.selectbox("Customer", customer_options)
    customer_id = selected_label.split(" - ")[0]
    cust_row = df[df["customer_id"] == customer_id].iloc[0].to_dict()
    _, recommended_product, _ = recommend_product_for_customer(cust_row)
    product_ctx = st.text_input(
        "Product in focus (auto-selected from customer's recommendation)",
        value=recommended_product or "Smart Term Plan Plus",
    )
    trigger_text = st.text_input("What did the customer ask?")

    if st.button("Trigger SOS"):
        result = handle_sos(cat_id, seller_id, customer_id, product_ctx, trigger_text)
        st.error(f"**{result['sos_id']} — {result['label']}**")
        st.markdown(f"**WHAT TO SAY:**\n\n> {result['what_to_say']}")
        st.markdown(f"**WHAT NOT TO SAY:**\n\n> ❌ {result['what_not_to_say']}")
        st.markdown(f"**NEXT ACTION:**\n\n> → {result['next_action']}")
        st.success(f"✅ Auto-logged. Record types: {', '.join(result['record_types'])} | Routed to: {result['route_to']}")
    if cat_id == "SOS-04":
            st.error("🚨 **High compliance risk:** This category involves return promises on market-linked products. Do not proceed without compliance review.")
    try:
        _log = pd.read_csv("data/sos_records.csv")
        c1, c2, c3 = st.columns(3)
        c1.metric("Total SOS", len(_log))
        c2.metric("Open", len(_log[_log["status"] == "open"]))
        c3.metric("Info gaps", len(_log[_log["record_type"].str.contains("info_gap", na=False)]))
    except Exception:
        pass
    st.subheader("SOS Log (latest 10)")
    try:
        log = pd.read_csv("data/sos_records.csv").tail(10)
        st.dataframe(log, use_container_width=True)
        st.download_button(
            "⬇️ Download full SOS log (CSV)",
            pd.read_csv("data/sos_records.csv").to_csv(index=False).encode("utf-8"),
            "sos_records.csv", "text/csv",
        )
    except Exception:
        st.write("No records yet.")

# ---------- Quick Lookup ----------
elif mode == "🔍 Quick Lookup":
    st.markdown('<div class="main-header">Quick Lookup</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Product-locked PDF search with source pages</div>', unsafe_allow_html=True)
    all_products = ["All products"] + sorted(set(
        product_name
        for products in FAMILY_TO_PRODUCTS.values()
        for product_name, _ in products
    ))
    product_ctx = st.selectbox("Active product", all_products, key="ql_product")
    if product_ctx == "All products":
        product_ctx = ""
    query = st.text_input("Search within this product's brochure")
    if st.button("Search"):
        with st.spinner("Searching..."):
            scoped_query = f"{product_ctx} {query}" if product_ctx else query
            if not ans and product_ctx:
                ans, retrieved = rag.answer(query)
            ans, retrieved = rag.answer(scoped_query)
            if not ans and product_ctx:
                ans, retrieved = rag.answer(query)
            if ans:
                st.markdown(ans)
                with st.expander("Retrieved sources"):
                    for doc, score in retrieved:
                        st.write(f"- {doc.metadata.get('source_file')} p.{doc.metadata.get('page')} (score {score:.2f})")
            else:
                st.warning("Not found in brochure → SOS-01 (Info gap)")
    st.subheader("Compare two products")
    col_a, col_b = st.columns(2)
    prod_a = col_a.selectbox("Product A", all_products, key="cmp_a")
    prod_b = col_b.selectbox("Product B", all_products,
                              index=1 if len(all_products) > 1 else 0, key="cmp_b")
    if st.button("Compare"):
        with st.spinner("Comparing..."):
            ans_a, ret_a = rag.answer(f"{prod_a} key features")
            ans_b, ret_b = rag.answer(f"{prod_b} key features")
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**{prod_a}**")
                st.markdown(ans_a[:600] if ans_a else "Not found in brochure")
                if ret_a:
                    srcs_a = ", ".join(set(
                        f"{doc.metadata.get('source_file','?')} p.{doc.metadata.get('page','?')}"
                        for doc, _ in ret_a[:2]
                    ))
                    st.caption(f"📚 {srcs_a}")
            with col2:
                st.markdown(f"**{prod_b}**")
                st.markdown(ans_b[:600] if ans_b else "Not found in brochure")
                if ret_b:
                    srcs_b = ", ".join(set(
                        f"{doc.metadata.get('source_file','?')} p.{doc.metadata.get('page','?')}"
                        for doc, _ in ret_b[:2]
                    ))
                    st.caption(f"📚 {srcs_b}")

# ---------- Ask Anything ----------
elif mode == "💬 Ask Anything":
    st.markdown('<div class="main-header">Ask Anything</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Free-text chat with the brochure knowledge base</div>', unsafe_allow_html=True)

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Ask about any product, clause, tax benefit, claim process..."):
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            with st.spinner("Searching brochures..."):
                ans, retrieved = rag.answer(prompt)
                if ans:
                    st.markdown(ans)
                    if retrieved:
                        with st.expander("Sources"):
                            for doc, score in retrieved[:3]:
                                st.write(f"- {doc.metadata.get('source_file')} p.{doc.metadata.get('page')} (score {score:.2f})")
                else:
                    st.warning("Not in brochure → SOS-01 (Info gap). Try rephrasing or use Quick Lookup.")
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": ans if ans else "Not found in brochure → SOS-01 (Info gap).",
        })
