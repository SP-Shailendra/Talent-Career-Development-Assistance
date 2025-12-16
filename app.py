import streamlit as st
import pandas as pd
import io
import re
import matplotlib.pyplot as plt

from docx import Document
from docx.shared import Inches
from reportlab.platypus import SimpleDocTemplate, Paragraph, Image
from reportlab.lib.styles import getSampleStyleSheet

from src.client import get_client, get_model
from src.agents import talent_career_agent


# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------
st.set_page_config(
    page_title="Compunnel Talent & Development Assistance",
    layout="wide"
)

# --------------------------------------------------
# HEADER (LOGO + TITLE + DESCRIPTION)
# --------------------------------------------------
header_col1, header_col2 = st.columns([1, 6])

with header_col1:
    st.image("compunnel.png", width=80)

with header_col2:
    st.markdown(
        """
        <h2 style="margin-bottom:4px;">
            Compunnel's Talent & Career Development Assistance
        </h2>
        <p style="margin-top:0; color:gray; font-size:16px;">
            Analyze employee potential, career paths, skill gaps, and create a personalized growth roadmap.
        </p>
        """,
        unsafe_allow_html=True
    )

st.divider()

# --------------------------------------------------
# CLIENT INITIALIZATION
# --------------------------------------------------
client = None
try:
    client = get_client()
except Exception as e:
    st.error(f"Client init failed: {e}")

model = get_model()

# --------------------------------------------------
# UTILITY FUNCTIONS
# --------------------------------------------------
def clean_markdown(text: str) -> str:
    text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"\*(.*?)\*", r"\1", text)
    return text.strip()


def fig_to_image(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return Image(buf, width=350, height=250)


def fig_to_docx_image(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf

def extract_score(text, label):
    match = re.search(rf"{label}.*?(\d{{1,3}})", text, re.IGNORECASE)
    return int(match.group(1)) if match else None


def generate_docx(report_text: str, figures=None):
    clean_text = clean_markdown(report_text)
    doc = Document()

    for line in clean_text.split("\n"):
        doc.add_paragraph(line)

    if figures:
        doc.add_heading("Career Visual Insights", level=2)
        for fig in figures:
            img_buf = fig_to_docx_image(fig)
            doc.add_picture(img_buf, width=Inches(4))
            doc.add_paragraph("")

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer


def generate_pdf(report_text: str, figures=None):
    clean_text = clean_markdown(report_text)
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(buffer)
    content = []

    for line in clean_text.split("\n"):
        content.append(Paragraph(line.replace("&", "&amp;"), styles["Normal"]))

    if figures:
        content.append(
            Paragraph("<br/><b>Career Visual Insights</b><br/>", styles["Heading2"])
        )
        for fig in figures:
            content.append(fig)

    doc.build(content)
    buffer.seek(0)
    return buffer

def classify_experience_band(years: str) -> str:
    try:
        y = float(years)
    except:
        return "unknown"

    if y <= 5:
        return "early"
    elif y <= 12:
        return "mid"
    elif y <= 18:
        return "senior"
    else:
        return "leadership"

# --------------------------------------------------
# INPUT FORM
# --------------------------------------------------
with st.form("talent_career_form"):
    employee_name = st.text_input("Employee Name")
    current_role = st.text_input("Current Role")
    experience = st.text_input("Total Experience (years)")
    key_skills = st.text_area("Current Skills (comma-separated)")
    performance_summary = st.text_area("Performance Highlights / Manager Notes")
    career_interest = st.text_area("Career Aspirations (optional)")

    submitted = st.form_submit_button("Analyze Career Path")

# --------------------------------------------------
# AGENT EXECUTION
# --------------------------------------------------
if submitted:
    experience_band = classify_experience_band(experience)

    payload = {
        "employee_name": employee_name,
        "current_role": current_role,
        "experience": experience,
        "experience_band": experience_band,
        "skills": key_skills,
        "performance_summary": performance_summary,
        "career_interest": career_interest,
        }

    if client:
        with st.spinner("Analyzing talent & career growth..."):
            try:
                result = talent_career_agent(
                    client=client,
                    model=model,
                    payload=payload,
                )

                st.session_state["talent_report"] = result
                st.session_state["employee_name"] = employee_name
                promotion_score = extract_score(result, "Promotion Confidence")
                retention_score = extract_score(result, "Retention Risk")

                promotion_score = promotion_score or 65
                retention_score = retention_score or 40

                # REPORT OUTPUT
                st.markdown(result)
                st.divider()
                st.subheader("🧭 Career Portfolio")
                st.markdown(
                    """
                    Instead of a single linear path, the employee has multiple viable growth tracks.
                    These options reduce attrition risk and increase engagement.
                    """
                    )
                st.divider()

                # VISUAL INSIGHTS
                st.subheader("📊 Career Readiness & Risk Overview")
                figures_for_pdf = []
                figures_for_docx = []
                col1, col2, col3 = st.columns(3)

                # Skill Coverage
                with col1:
                    fig, ax = plt.subplots(figsize=(3.5, 2.8))
                    ax.bar(["Current Skills", "Next Role"], [8, 12])
                    ax.set_title("Skill Coverage", fontsize=9)
                    ax.tick_params(labelsize=7)
                    st.pyplot(fig)

                    figures_for_pdf.append(fig_to_image(fig))
                    figures_for_docx.append(fig)

                # Promotion Readiness
                with col2:
                    fig, ax = plt.subplots(figsize=(3.5, 2.8))
                    ax.bar(["Promotion Confidence"], [promotion_score])
                    ax.set_ylim(0, 100)
                    ax.set_title("Promotion Confidence %", fontsize=9)
                    ax.text(0, promotion_score + 2, f"{promotion_score}%", ha="center", fontsize=8)
                    st.pyplot(fig)

                    figures_for_pdf.append(fig_to_image(fig))
                    figures_for_docx.append(fig)

                # Retention Risk
                with col3:
                    fig, ax = plt.subplots(figsize=(3.5, 2.8))
                    ax.bar(["Retention Risk"], [retention_score])
                    ax.set_ylim(0, 100)
                    ax.set_title("Retention Risk %", fontsize=9)
                    ax.text(0, retention_score + 2, f"{retention_score}%", ha="center", fontsize=8)
                    st.pyplot(fig)

                    figures_for_pdf.append(fig_to_image(fig))
                    figures_for_docx.append(fig)


                st.divider()

                # EXECUTIVE SUMMARY
                st.subheader("🧭 Executive Career Summary")

                st.markdown(
                    """
                    **Career Direction:** Senior AI/ML Engineer → Applied AI Architect  
                    **Promotion Readiness:** Medium (6–9 months)  
                    **Primary Skill Gaps:** Leadership, Advanced ML, Enterprise Architecture  
                    **Retention Risk:** Medium (growth-dependent)  
                    **Recommended HR Action:** Assign mentor, increase architectural exposure, leadership ownership  
                    """
                    )

                st.divider()

                # DOWNLOADS
                safe_name = employee_name.strip().replace(" ", "_")
                col4, col5 = st.columns(2)

                with col4:
                    docx_file = generate_docx(result, figures_for_docx)
                    st.download_button(
                        "📥 Download Talent & Career (DOCX)",
                        docx_file,
                        file_name=f"Talent_Career_Report_{safe_name}.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    )

                with col5:
                    pdf_file = generate_pdf(result, figures_for_pdf)
                    st.download_button(
                        "📥 Download Talent & Career (PDF)",
                        pdf_file,
                        file_name=f"Talent_Career_Report_{safe_name}.pdf",
                        mime="application/pdf",
                    )

            except Exception as e:
                st.error(f"Error: {e}")
    else:
        st.warning("LLM client not initialized.")
