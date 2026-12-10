import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="VetSupply AI", page_icon="🐾", layout="wide")
DATA_FILE = Path(__file__).with_name("vetsupply_inventory.csv")
COLUMNS = ["Supply", "Quantity in stock", "Used per week", "Supplier lead time (days)"]

def load_data():
    if DATA_FILE.exists():
        try:
            data = pd.read_csv(DATA_FILE)
            for col in COLUMNS:
                if col not in data.columns:
                    data[col] = 0 if col != "Supply" else ""
            return data[COLUMNS]
        except Exception:
            st.error("The saved inventory file could not be read.")
    return pd.DataFrame(columns=COLUMNS)

def save_data(data):
    data.to_csv(DATA_FILE, index=False)

st.title("🐾 VetSupply AI")
st.subheader("Veterinary supply inventory and reorder helper")
st.write("Track clinic supplies and estimate when they may run out. This is a student prototype, not a replacement for staff checks.")

inventory = load_data()

st.header("1. Add a supply")
with st.form("add_form", clear_on_submit=True):
    name = st.text_input("Supply name", placeholder="Example: Exam gloves")
    c1, c2, c3 = st.columns(3)
    with c1:
        quantity = st.number_input("How many are in stock?", min_value=0, value=0, step=1)
    with c2:
        weekly_use = st.number_input("How many are used each week?", min_value=0.0, value=0.0, step=1.0)
    with c3:
        delivery_days = st.number_input("Supplier delivery time (days)", min_value=0, value=7, step=1)
    submitted = st.form_submit_button("Add supply")
    if submitted:
        if not name.strip():
            st.error("Please enter a supply name.")
        else:
            new_row = pd.DataFrame([{
                "Supply": name.strip(),
                "Quantity in stock": int(quantity),
                "Used per week": float(weekly_use),
                "Supplier lead time (days)": int(delivery_days)
            }])
            inventory = pd.concat([inventory, new_row], ignore_index=True)
            save_data(inventory)
            st.success("Supply added!")
            st.rerun()

st.header("2. Your inventory")
if inventory.empty:
    st.info("No supplies yet. Add your first supply above.")
else:
    results = inventory.copy()

    def days_left(row):
        if row["Used per week"] <= 0:
            return None
        return round(row["Quantity in stock"] / row["Used per week"] * 7)

    results["Estimated days until empty"] = results.apply(days_left, axis=1)

    def reminder(row):
        days = row["Estimated days until empty"]
        if pd.isna(days):
            return "Add weekly usage"
        if days <= row["Supplier lead time (days)"]:
            return "REORDER NOW"
        if days <= row["Supplier lead time (days)"] + 7:
            return "Reorder soon"
        return "Stock looks okay"

    results["Reorder reminder"] = results.apply(reminder, axis=1)
    shown = results.copy()
    shown["Estimated days until empty"] = shown["Estimated days until empty"].apply(
        lambda x: "Unknown" if pd.isna(x) else f"{int(x)} days"
    )
    st.dataframe(shown, use_container_width=True, hide_index=True)

    urgent = results[results["Reorder reminder"] == "REORDER NOW"]
    soon = results[results["Reorder reminder"] == "Reorder soon"]
    c1, c2 = st.columns(2)
    c1.metric("Items to reorder now", len(urgent))
    c2.metric("Items to reorder soon", len(soon))
    if not urgent.empty:
        st.warning("Reorder now: " + ", ".join(urgent["Supply"].astype(str)))
    if not soon.empty:
        st.info("Reorder soon: " + ", ".join(soon["Supply"].astype(str)))

    st.caption("Calculation: (quantity in stock ÷ average weekly use) × 7. The app flags supplies when the estimated days remaining are close to the supplier delivery time.")

    st.header("3. Update or remove a supply")
    choices = inventory["Supply"].astype(str).tolist()
    selected = st.selectbox("Choose a supply", choices)
    index = inventory.index[inventory["Supply"].astype(str) == selected][0]

    with st.form("edit_form"):
        st.write("Update " + selected)
        e1, e2, e3 = st.columns(3)
        with e1:
            q2 = st.number_input("New quantity", min_value=0, value=int(inventory.loc[index, "Quantity in stock"]), step=1)
        with e2:
            u2 = st.number_input("New weekly use", min_value=0.0, value=float(inventory.loc[index, "Used per week"]), step=1.0)
        with e3:
            d2 = st.number_input("New delivery time (days)", min_value=0, value=int(inventory.loc[index, "Supplier lead time (days)"]), step=1)
        update = st.form_submit_button("Save changes")
        if update:
            inventory.loc[index, "Quantity in stock"] = int(q2)
            inventory.loc[index, "Used per week"] = float(u2)
            inventory.loc[index, "Supplier lead time (days)"] = int(d2)
            save_data(inventory)
            st.success("Changes saved.")
            st.rerun()

    if st.button("Remove selected supply"):
        inventory = inventory.drop(index=index).reset_index(drop=True)
        save_data(inventory)
        st.success("Supply removed.")
        st.rerun()

st.divider()
st.caption("VetSupply AI student prototype. Use sample data while testing; do not enter patient information or confidential clinic data.")
