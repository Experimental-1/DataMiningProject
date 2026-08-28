from pathlib import Path
import sys

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.utils import format_brl


st.set_page_config(page_title="Olist Commerce Intelligence", page_icon="📦", layout="wide")


@st.cache_data
def load_data():
    sales = pd.read_csv(
        ROOT / "data" / "interim" / "olist_delivered_sales.csv",
        parse_dates=["order_purchase_timestamp"],
        low_memory=False,
    )
    segments = pd.read_csv(ROOT / "data" / "processed" / "customer_segments.csv")
    rules = pd.read_csv(ROOT / "data" / "processed" / "association_rules.csv")
    return sales, segments, rules


sales, segments, rules = load_data()
order_level = sales.groupby("order_id").agg(
    order_value=("item_total", "sum"),
    delivery_days=("delivery_days", "first"),
).reset_index()

st.title("Olist Commerce Intelligence")
st.caption("Data Warehouse and Data Mining for Brazilian E-Commerce")

section = st.sidebar.radio(
    "Section",
    [
        "Executive Overview",
        "Sales Analysis",
        "Customer Analysis",
        "Customer Segmentation",
        "Delivery Analysis",
        "Product Patterns",
    ],
)

if section == "Executive Overview":
    columns = st.columns(5)
    columns[0].metric("Orders", f"{sales['order_id'].nunique():,}")
    columns[1].metric("Customers", f"{sales['customer_unique_id'].nunique():,}")
    columns[2].metric("Revenue", format_brl(sales["item_total"].sum()))
    columns[3].metric("Average Order Value", format_brl(order_level["order_value"].mean()))
    columns[4].metric("Average Delivery", f"{order_level['delivery_days'].mean():.1f} days")

    monthly = sales.assign(
        month=sales["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()
    ).groupby("month").agg(orders=("order_id", "nunique"), revenue=("item_total", "sum"))
    st.subheader("Monthly Performance")
    st.line_chart(monthly[["orders"]])
    st.line_chart(monthly[["revenue"]])

elif section == "Sales Analysis":
    st.subheader("Sales Analysis")
    state_sales = sales.groupby("customer_state").agg(
        orders=("order_id", "nunique"), revenue=("item_total", "sum")
    ).sort_values("revenue", ascending=False)
    st.bar_chart(state_sales.head(12)["revenue"])
    st.dataframe(state_sales.style.format({"revenue": "R$ {:,.2f}"}), use_container_width=True)

elif section == "Customer Analysis":
    st.subheader("Customer Analysis")
    customer_orders = sales.groupby("customer_unique_id").agg(
        orders=("order_id", "nunique"), spending=("item_total", "sum")
    )
    repeat_rate = customer_orders["orders"].gt(1).mean() * 100
    left, right = st.columns(2)
    left.metric("Repeat-Customer Rate", f"{repeat_rate:.2f}%")
    right.metric("Median Customer Spending", format_brl(customer_orders["spending"].median()))
    st.bar_chart(customer_orders["orders"].value_counts().sort_index().head(5))
    st.caption("Customers are identified by customer_unique_id; orders above five are grouped out of this compact view.")

elif section == "Customer Segmentation":
    st.subheader("Customer Segmentation")
    profiles = segments.groupby("Segment").agg(
        customers=("customer_unique_id", "count"),
        average_recency=("Recency", "mean"),
        average_frequency=("Frequency", "mean"),
        average_monetary=("Monetary", "mean"),
        total_revenue=("Monetary", "sum"),
    ).round(2)
    st.bar_chart(profiles["customers"])
    st.dataframe(profiles, use_container_width=True)

elif section == "Delivery Analysis":
    st.subheader("Delivery Analysis")
    delivery = sales.drop_duplicates("order_id").dropna(subset=["delivery_days"])
    state_delivery = delivery.groupby("customer_state").agg(
        orders=("order_id", "nunique"), average_delivery_days=("delivery_days", "mean")
    ).query("orders >= 100").sort_values("average_delivery_days", ascending=False)
    st.metric("Average Delivery Time", f"{delivery['delivery_days'].mean():.1f} days")
    st.bar_chart(state_delivery.head(12)["average_delivery_days"])
    st.caption("State ranking includes states with at least 100 delivered orders.")

else:
    st.subheader("Product Patterns")
    basket_sizes = sales[["order_id", "product_id"]].drop_duplicates().groupby("order_id").size()
    left, right = st.columns(2)
    left.metric("Multi-Product Baskets", f"{basket_sizes.gt(1).mean() * 100:.2f}%")
    right.metric("Repeated Product Pairs", f"{len(rules):,}")
    st.warning(
        "Most delivered orders contain one unique product. Pair patterns are exploratory and use ProductID because names and categories are unavailable."
    )
    shown = rules.head(20).copy()
    st.dataframe(
        shown.style.format(
            {"support": "{:.4%}", "confidence_a_to_b": "{:.2%}", "confidence_b_to_a": "{:.2%}", "lift": "{:.2f}"}
        ),
        use_container_width=True,
    )

