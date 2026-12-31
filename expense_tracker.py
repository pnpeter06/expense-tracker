import streamlit as st
import pandas as pd
from datetime import datetime
import os

st.set_page_config(page_title="Expense Tracker", layout="centered", page_icon="💰")

# ---------- File Storage Setup ----------
DATA_FILE = "expenses_current.csv"
HISTORY_DIR = "expense_history"
COLUMNS = ["Date", "Person", "Category", "Amount (SAR)", "Note"]

os.makedirs(HISTORY_DIR, exist_ok=True)


def load_data():
    if os.path.exists(DATA_FILE):
        try:
            df = pd.read_csv(DATA_FILE)
            if not df.empty:
                return df
        except Exception:
            pass
    return pd.DataFrame(columns=COLUMNS)


def save_data(df):
    df.to_csv(DATA_FILE, index=False)


def archive_and_start_new(label: str):
    df = load_data()
    if not df.empty:
        safe_label = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in label.strip())
        if not safe_label:
            safe_label = datetime.today().strftime("%Y-%m")
        timestamp = datetime.today().strftime("%Y%m%d_%H%M%S")
        archive_path = os.path.join(HISTORY_DIR, f"{safe_label}_{timestamp}.csv")
        df.to_csv(archive_path, index=False)
        # Clear current active sheet
        save_data(pd.DataFrame(columns=COLUMNS))
        return archive_path
    return None


def get_history_files():
    if not os.path.exists(HISTORY_DIR):
        return []
    files = [f for f in os.listdir(HISTORY_DIR) if f.endswith(".csv")]
    return sorted(files, reverse=True)


# ---------- Styling ----------
st.markdown("""
    <style>
    .summary-box {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 14px 16px;
        margin: 10px 0;
    }
    .split-row {
        display: flex;
        justify-content: space-between;
        gap: 10px;
        margin-top: 8px;
    }
    .pill-pay {
        flex: 1;
        background-color: #fff7ed;
        border: 1px solid #fdba74;
        border-radius: 8px;
        padding: 10px 12px;
        color: #9a3412;
        font-weight: 600;
    }
    .pill-receive {
        flex: 1;
        background-color: #eff6ff;
        border: 1px solid #93c5fd;
        border-radius: 8px;
        padding: 10px 12px;
        color: #1e40af;
        font-weight: 600;
    }
    </style>
""", unsafe_allow_html=True)

PEOPLE = ["Rabeash", "Najmudheen"]
CATEGORIES = [
    "Taxi", "Food", "Vegetable", "Groceries", "Chicken",
    "Fish", "Fruits", "Milk", "Gas", "Drinking water", "Other Items"
]

# ---------- Sidebar: New Page & History ----------
with st.sidebar:
    st.header("📁 Sheets & History")

    # Start a new sheet (saves current sheet to history first)
    st.subheader("Start New Page")
    default_label = datetime.today().strftime("%Y-%m")
    sheet_label = st.text_input("Name for current sheet before closing", value=default_label)
    if st.button("Archive Current & Start New"):
        saved_path = archive_and_start_new(sheet_label)
        if saved_path:
            st.success(f"Saved to history! Started a fresh sheet.")
            st.rerun()
        else:
            st.warning("Current sheet is already empty.")

    st.markdown("---")
    st.subheader("View Sheet")
    history_files = get_history_files()
    view_options = ["Current Active Sheet"] + history_files
    selected_view = st.selectbox("Select Sheet", view_options)


# ---------- Helper to Render Summary & Log ----------
def render_expense_view(df: pd.DataFrame, title: str, is_current: bool = True):
    st.title(title)

    if is_current:
        with st.form("expense_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                date = st.date_input("Date", value=datetime.today())
                person = st.selectbox("Person", PEOPLE)
                category = st.selectbox("Category", CATEGORIES)
            with col2:
                amount = st.number_input("Amount (SAR)", min_value=0.0, step=0.5, format="%.2f")
                note = st.text_input("Note (optional)")

            submitted = st.form_submit_button("Add Expense")
            if submitted:
                if amount > 0:
                    new_row = pd.DataFrame([{
                        "Date": date.strftime("%Y-%m-%d"),
                        "Person": person,
                        "Category": category,
                        "Amount (SAR)": round(float(amount), 2),
                        "Note": note.strip()
                    }])
                    df = pd.concat([df, new_row], ignore_index=True)
                    save_data(df)  # Auto-save to local CSV
                    st.success(f"Added & saved {amount:.2f} SAR for {person} ({category}).")
                    st.rerun()
                else:
                    st.warning("Please enter an amount greater than 0.")

    if not df.empty:
        combined_total = float(df["Amount (SAR)"].sum())
        share_per_person = combined_total / 2

        person_totals = df.groupby("Person")["Amount (SAR)"].sum()
        rabeash_total = float(person_totals.get("Rabeash", 0.0))
        najmudheen_total = float(person_totals.get("Najmudheen", 0.0))

        rabeash_diff = rabeash_total - share_per_person
        najm_diff = najmudheen_total - share_per_person

        st.markdown("---")
        st.subheader("📊 Expense Overview")

        c1, c2, c3 = st.columns(3)
        c1.metric("Combined Total", f"{combined_total:.2f} SAR")
        c2.metric("Rabeash Paid", f"{rabeash_total:.2f} SAR")
        c3.metric("Najmudheen Paid", f"{najmudheen_total:.2f} SAR")

        # 50/50 Settlement Summary
        if rabeash_diff < 0:
            rabeash_text = f"Rabeash needs to pay: {abs(rabeash_diff):.2f} SAR"
            rabeash_class = "pill-pay"
        elif rabeash_diff > 0:
            rabeash_text = f"Rabeash gets back: +{rabeash_diff:.2f} SAR"
            rabeash_class = "pill-receive"
        else:
            rabeash_text = "Rabeash is settled (0.00 SAR)"
            rabeash_class = "pill-receive"

        if najm_diff < 0:
            najm_text = f"Najmudheen needs to pay: {abs(najm_diff):.2f} SAR"
            najm_class = "pill-pay"
        elif najm_diff > 0:
            najm_text = f"Najmudheen gets back: +{najm_diff:.2f} SAR"
            najm_class = "pill-receive"
        else:
            najm_text = "Najmudheen is settled (0.00 SAR)"
            najm_class = "pill-receive"

        st.markdown(f"""
            <div class="summary-box">
                <div><strong>50/50 Share:</strong> {share_per_person:.2f} SAR per person</div>
                <div class="split-row">
                    <div class="{rabeash_class}">{rabeash_text}</div>
                    <div class="{najm_class}">{najm_text}</div>
                </div>
            </div>
        """, unsafe_allow_html=True)

        st.subheader("📜 Detailed Log")
        st.dataframe(df, use_container_width=True, hide_index=True)

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download CSV",
            data=csv,
            file_name=f"expenses_{datetime.today().strftime('%Y%m%d')}.csv",
            mime="text/csv",
        )
    else:
        st.info("No expenses added in this sheet yet.")


# ---------- Main Routing ----------
if selected_view == "Current Active Sheet":
    current_df = load_data()
    render_expense_view(current_df, "💰 Expense Tracker", is_current=True)
else:
    history_path = os.path.join(HISTORY_DIR, selected_view)
    history_df = pd.read_csv(history_path)
    render_expense_view(history_df, f"🗂️ History: {selected_view.replace('.csv', '')}", is_current=False)