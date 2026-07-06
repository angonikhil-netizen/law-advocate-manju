import streamlit as st
from io import BytesIO
from fpdf import FPDF

from app import TEMPLATES, render_document

st.set_page_config(page_title="Law Advocate Manju — Templates", layout="wide")
st.title("Law Advocate Manju — Template Builder (Streamlit)")

template_titles = [t["title"] for t in TEMPLATES]
selected_title = st.sidebar.selectbox("Choose a template", template_titles)
template = next(t for t in TEMPLATES if t["title"] == selected_title)

st.header(template["title"])
st.write(template.get("description", ""))

with st.form("template_form"):
    values = {}
    for field in template.get("fields", []):
        name = field["name"]
        label = field.get("label", name)
        ftype = field.get("type", "text")
        placeholder = field.get("placeholder", "")
        if ftype == "textarea":
            values[name] = st.text_area(label, value="", height=field.get("rows", 3), placeholder=placeholder)
        else:
            values[name] = st.text_input(label, value="", placeholder=placeholder)

    submitted = st.form_submit_button("Preview")

if submitted:
    content = render_document(template, values)

    st.subheader("Preview")
    st.code(content, language=None)

    # Download as text
    st.download_button("Download .txt", data=content, file_name=f"{template['slug']}.txt", mime="text/plain")

    # Generate PDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    try:
        pdf.set_font("Helvetica", size=12)
    except Exception:
        pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 8, content)
    pdf_output = pdf.output(dest="S")
    if isinstance(pdf_output, str):
        pdf_bytes = pdf_output.encode("latin-1")
    else:
        pdf_bytes = pdf_output

    st.download_button("Download PDF", data=pdf_bytes, file_name=f"{template['slug']}.pdf", mime="application/pdf")

    st.success("Preview generated. Use the buttons above to download the document.")
