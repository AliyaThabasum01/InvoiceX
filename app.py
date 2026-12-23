
import streamlit as st
import pandas as pd
import io
from datetime import date
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)

st.set_page_config(
    page_title="InvoiceX",
    page_icon="🧾",
    layout="wide"
)

# ---------- CUSTOM DESIGN ----------
st.markdown("""
<style>
.stApp {
    background: #0b1020;
    color: #f1f5f9;
}
[data-testid="stSidebar"] {
    background: #121b30;
}
h1, h2, h3 {
    color: #e2e8f0;
}
div.stButton > button,
div.stDownloadButton > button {
    background: #7657f6;
    color: white;
    border: none;
    border-radius: 9px;
    font-weight: 600;
}
div.stButton > button:hover,
div.stDownloadButton > button:hover {
    background: #6042df;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# ---------- SESSION STORAGE ----------
if "invoices" not in st.session_state:
    st.session_state.invoices = []

def money(value):
    return f"₹{value:,.2f}"

def calculate_invoice(items, tax_rate):
    subtotal = sum(
        item["Quantity"] * item["Unit Price"]
        for item in items
    )
    tax = subtotal * tax_rate / 100
    return subtotal, tax, subtotal + tax

# ---------- PDF GENERATOR ----------
def generate_pdf(invoice):
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="InvoiceTitle",
        parent=styles["Title"],
        fontSize=26,
        textColor=colors.HexColor("#6042df"),
        spaceAfter=12
    ))

    story = []

    story.append(Paragraph("INVOICE", styles["InvoiceTitle"]))
    story.append(Paragraph(
        f"<b>Invoice Number:</b> {invoice['number']}<br/>"
        f"<b>Date:</b> {invoice['date']}",
        styles["Normal"]
    ))
    story.append(Spacer(1, 18))

    story.append(Paragraph("<b>From</b>", styles["Heading2"]))
    story.append(Paragraph(
        f"{invoice['business']}<br/>{invoice['business_address']}",
        styles["Normal"]
    ))
    story.append(Spacer(1, 12))

    story.append(Paragraph("<b>Bill To</b>", styles["Heading2"]))
    story.append(Paragraph(
        f"{invoice['customer']}<br/>{invoice['customer_email']}<br/>"
        f"{invoice['customer_address']}",
        styles["Normal"]
    ))
    story.append(Spacer(1, 22))

    table_data = [
        ["Item", "Quantity", "Unit Price", "Total"]
    ]

    for item in invoice["items"]:
        total = item["Quantity"] * item["Unit Price"]
        table_data.append([
            item["Item"],
            str(item["Quantity"]),
            money(item["Unit Price"]),
            money(total)
        ])

    table = Table(
        table_data,
        colWidths=[75 * mm, 25 * mm, 35 * mm, 35 * mm]
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6042df")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("PADDING", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#f3f4f6")])
    ]))

    story.append(table)
    story.append(Spacer(1, 20))

    totals = [
        ["Subtotal", money(invoice["subtotal"])],
        [f"Tax ({invoice['tax_rate']}%)", money(invoice["tax"])],
        ["GRAND TOTAL", money(invoice["total"])]
    ]

    total_table = Table(totals, colWidths=[110 * mm, 60 * mm])
    total_table.setStyle(TableStyle([
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
        ("TEXTCOLOR", (0, 2), (-1, 2), colors.HexColor("#6042df")),
        ("FONTSIZE", (0, 2), (-1, 2), 13),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("LINEABOVE", (0, 2), (-1, 2), 1, colors.HexColor("#6042df"))
    ]))

    story.append(total_table)
    story.append(Spacer(1, 35))
    story.append(Paragraph(
        "Thank you for your business!",
        styles["Heading2"]
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

# ---------- SIDEBAR ----------
st.sidebar.title("🧾 InvoiceX")
st.sidebar.caption("Smart Billing Workspace")

page = st.sidebar.radio(
    "NAVIGATION",
    ["Dashboard", "Create Invoice", "Invoice History"]
)

st.sidebar.divider()
st.sidebar.caption("VERSION 1.0")

# ---------- DASHBOARD ----------
if page == "Dashboard":
    st.title("Welcome to InvoiceX 👋")
    st.write("Your professional invoice and billing workspace.")

    invoices = st.session_state.invoices

    total_revenue = sum(i["total"] for i in invoices)
    total_invoices = len(invoices)
    total_customers = len(set(i["customer"] for i in invoices))

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Invoices", total_invoices)
    c2.metric("Total Billed", money(total_revenue))
    c3.metric("Unique Customers", total_customers)

    st.divider()
    st.subheader("📊 Billing Overview")

    if invoices:
        df = pd.DataFrame(invoices)
        st.bar_chart(
            df.set_index("number")["total"],
            x_label="Invoice",
            y_label="Amount (₹)"
        )

        st.subheader("Recent Invoices")
        recent = df[["number", "customer", "date", "total"]].tail(5)
        st.dataframe(recent, use_container_width=True, hide_index=True)
    else:
        st.info("No invoices yet. Create your first invoice!")

    st.caption("Invoice records are currently stored for this app session.")

# ---------- CREATE INVOICE ----------
elif page == "Create Invoice":
    st.title("➕ Create New Invoice")
    st.write("Fill in the details to generate a professional invoice.")

    with st.form("invoice_form"):
        st.subheader("Business Details")
        business = st.text_input("Business / Your Name")
        business_address = st.text_area("Business Address")

        st.divider()
        st.subheader("Customer Details")

        customer = st.text_input("Customer Name")
        customer_email = st.text_input("Customer Email")
        customer_address = st.text_area("Customer Address")

        st.divider()
        st.subheader("Invoice Information")

        invoice_date = st.date_input("Invoice Date", value=date.today())
        tax_rate = st.number_input(
            "Tax Rate (%)",
            min_value=0.0,
            max_value=100.0,
            value=18.0,
            step=0.5
        )

        st.divider()
        st.subheader("Products / Services")
        st.caption("Add rows for each product or service.")

        initial_items = pd.DataFrame([
            {"Item": "", "Quantity": 1, "Unit Price": 0.0}
        ])

        edited_items = st.data_editor(
            initial_items,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "Item": st.column_config.TextColumn(
                    "Item / Description",
                    required=True
                ),
                "Quantity": st.column_config.NumberColumn(
                    "Quantity",
                    min_value=1,
                    step=1
                ),
                "Unit Price": st.column_config.NumberColumn(
                    "Unit Price (₹)",
                    min_value=0.0,
                    format="%.2f"
                )
            }
        )

        submitted = st.form_submit_button(
            "Generate Invoice",
            use_container_width=True
        )

    if submitted:
        valid_items = edited_items.dropna(subset=["Item"])
        valid_items = valid_items[
            valid_items["Item"].astype(str).str.strip() != ""
        ]

        if not business.strip() or not customer.strip():
            st.error("Please enter both business and customer names.")
        elif valid_items.empty:
            st.error("Please add at least one product or service.")
        elif (
            (valid_items["Quantity"] < 1).any()
            or (valid_items["Unit Price"] < 0).any()
        ):
            st.error("Please check item quantities and prices.")
        else:
            items = valid_items.to_dict("records")
            subtotal, tax, total = calculate_invoice(items, tax_rate)

            number = f"INV-{len(st.session_state.invoices) + 1:04d}"

            invoice = {
                "number": number,
                "date": invoice_date.strftime("%d %b %Y"),
                "business": business.strip(),
                "business_address": business_address,
                "customer": customer.strip(),
                "customer_email": customer_email,
                "customer_address": customer_address,
                "items": items,
                "tax_rate": tax_rate,
                "subtotal": subtotal,
                "tax": tax,
                "total": total
            }

            st.session_state.invoices.append(invoice)
            st.session_state.latest_invoice = invoice

            st.success(f"Invoice {number} created successfully!")
            st.balloons()

    if "latest_invoice" in st.session_state:
        invoice = st.session_state.latest_invoice
        st.divider()
        st.subheader("Generated Invoice Summary")

        a, b, c = st.columns(3)
        a.metric("Subtotal", money(invoice["subtotal"]))
        b.metric("Tax", money(invoice["tax"]))
        c.metric("Total", money(invoice["total"]))

        pdf = generate_pdf(invoice)

        st.download_button(
            "⬇️ Download Invoice PDF",
            data=pdf,
            file_name=f"{invoice['number']}.pdf",
            mime="application/pdf",
            use_container_width=True
        )

# ---------- INVOICE HISTORY ----------
elif page == "Invoice History":
    st.title("📚 Invoice History")
    invoices = st.session_state.invoices

    if not invoices:
        st.info("Your invoice history is empty.")
    else:
        search = st.text_input("🔍 Search by invoice number or customer")

        filtered = [
            invoice for invoice in invoices
            if search.lower() in invoice["number"].lower()
            or search.lower() in invoice["customer"].lower()
        ]

        for invoice in filtered[::-1]:
            with st.container(border=True):
                st.subheader(invoice["number"])
                st.write(f"**Customer:** {invoice['customer']}")
                st.write(f"**Date:** {invoice['date']}")
                st.write(f"**Total:** {money(invoice['total'])}")

                pdf = generate_pdf(invoice)

                st.download_button(
                    "⬇️ Download PDF",
                    data=pdf,
                    file_name=f"{invoice['number']}.pdf",
                    mime="application/pdf",
                    key=f"pdf_{invoice['number']}"
                )

        if filtered:
            export_data = pd.DataFrame([
                {
                    "Invoice": i["number"],
                    "Customer": i["customer"],
                    "Date": i["date"],
                    "Subtotal": i["subtotal"],
                    "Tax": i["tax"],
                    "Total": i["total"]
                }
                for i in filtered
            ])

            st.download_button(
                "📥 Export Invoice History CSV",
                export_data.to_csv(index=False).encode("utf-8"),
                "invoicex_history.csv",
                "text/csv"
            )

st.sidebar.divider()
st.sidebar.caption("Made with Streamlit ❤️")
