"""
Script to generate sample enterprise policy PDFs for FLYYY.AI testing and evaluation.
"""

import os
from fpdf import FPDF


def create_pdf(filename: str, title: str, sections: list):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, text=title, new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(5)

    pdf.set_font("Helvetica", "I", 10)
    pdf.cell(0, 6, text="FLYYY.AI Enterprise Compliance & Governance Manual (Internal)", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.line(10, 30, 200, 30)
    pdf.ln(10)

    for section_title, paragraphs in sections:
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 8, text=section_title, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

        pdf.set_font("Helvetica", "", 10)
        for p in paragraphs:
            pdf.multi_cell(0, 6, text=p)
            pdf.ln(3)
        pdf.ln(4)

    os.makedirs(os.path.dirname(filename), exist_ok=True)
    pdf.output(filename)
    print(f"Generated {filename}")


if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(__file__), "sample_policies")

    # 1. Infrastructure SLA & Capacity Governance
    infra_sections = [
        (
            "1. Infrastructure Performance & Resource Utilization",
            [
                "Our production database servers must operate with CPU utilization below 85% under normal operating conditions.",
                "Memory usage across all production systems must remain below 70% of provisioned capacity.",
                "System administrators are required to actively monitor these thresholds across all production instances.",
            ],
        ),
        (
            "2. High Availability & Disaster Recovery",
            [
                "We keep auto-scaling enabled for all production workloads.",
                "All production databases must have automated backups running at least every 24 hours.",
                "Regular recovery drills should be verified on a quarterly basis.",
            ],
        ),
    ]
    create_pdf(
        os.path.join(out_dir, "infrastructure_governance.pdf"),
        "Infrastructure SLA & Capacity Governance",
        infra_sections,
    )

    # 2. AI/ML Model Governance
    ai_sections = [
        (
            "1. Model Quality & Performance Verification",
            [
                "All production ML models must maintain a minimum accuracy of 90% on their validation dataset.",
                "Inference latency for customer-facing models must not exceed 200 milliseconds at the 95th percentile.",
            ],
        ),
        (
            "2. Ethical AI & Bias Monitoring",
            [
                "Bias monitoring must be enabled for all models processing personal data.",
                "Continuous monitoring logs must be preserved for regulatory audit inspection.",
            ],
        ),
    ]
    create_pdf(
        os.path.join(out_dir, "ai_model_governance.pdf"),
        "AI/ML Model Governance Policy",
        ai_sections,
    )
