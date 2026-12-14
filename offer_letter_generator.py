import copy
import re
from datetime import date, datetime
from pathlib import Path
from xml.sax.saxutils import escape

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

# Etunes Online Offer Portal PDF generator.
# Uses the original Etunes letterhead PDF as the page background.
BASE_DIR = Path(__file__).resolve().parent
LETTERHEAD_FILE = BASE_DIR / "letterhead.pdf"
SIGNATURE_FILE = BASE_DIR / "authorized_signature.png"

COMPANY_NAME = "E-Tunes Experience Management"
SIGNATORY_NAME = "Aqeeb Shariff"
SIGNATORY_ROLE = "Human Resources"
COMPANY_EMAIL = "Admin@etuneconsulting.in"
COMPANY_PHONE = "+91 9066772453"

DARK_TEAL = colors.HexColor("#00616B")
DARK_TEXT = colors.HexColor("#222222")
GREY = colors.HexColor("#666666")
LIGHT_GREY = colors.HexColor("#CBD5D8")
PALE_TEAL = colors.HexColor("#F0F8F8")

LEFT_MARGIN = 21 * mm
RIGHT_MARGIN = 21 * mm
PAGE1_TOP_MARGIN = 58 * mm
PAGE2_TOP_MARGIN = 27 * mm
BOTTOM_MARGIN = 16 * mm


def _value(employee, key, default=""):
    value = employee.get(key, default)
    return "" if value is None else str(value).strip()


def _format_date(value):
    if value is None or value == "":
        return "To be confirmed"
    if isinstance(value, (datetime, date)):
        return value.strftime("%d %B %Y")
    raw = str(value).strip()
    for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y",
                "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw, fmt).strftime("%d %B %Y")
        except ValueError:
            continue
    return raw


def _money(value):
    try:
        amount = float(value)
    except (TypeError, ValueError):
        raise ValueError("A valid monthly salary is required.")
    if amount <= 0:
        raise ValueError("Monthly salary must be greater than zero.")
    return f"Rs. {amount:,.2f}", amount


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="OfferTitle", parent=styles["Heading1"],
        fontName="Helvetica-Bold", fontSize=13, leading=16,
        alignment=1, textColor=DARK_TEAL,
        spaceBefore=1.5 * mm, spaceAfter=4 * mm, keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="OfferBody", parent=styles["BodyText"],
        fontName="Helvetica", fontSize=9.5, leading=12.5,
        alignment=0, textColor=DARK_TEXT,
        spaceBefore=0, spaceAfter=2.2 * mm,
        allowWidows=0, allowOrphans=0, wordWrap="LTR",
    ))
    styles.add(ParagraphStyle(
        name="OfferHeading", parent=styles["Heading2"],
        fontName="Helvetica-Bold", fontSize=10.5, leading=13,
        alignment=0, textColor=DARK_TEAL,
        spaceBefore=3.0 * mm, spaceAfter=1.4 * mm,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="OfferSmall", parent=styles["Normal"],
        fontName="Helvetica", fontSize=8.2, leading=10.2,
        alignment=0, textColor=GREY, spaceAfter=0.7 * mm,
    ))
    styles.add(ParagraphStyle(
        name="MetadataLabel", parent=styles["Normal"],
        fontName="Helvetica-Bold", fontSize=7.5, leading=9,
        textColor=GREY, spaceAfter=1,
    ))
    styles.add(ParagraphStyle(
        name="MetadataValue", parent=styles["Normal"],
        fontName="Helvetica-Bold", fontSize=8.5, leading=10.5,
        textColor=DARK_TEXT, wordWrap="LTR",
    ))
    styles.add(ParagraphStyle(
        name="Signatory", parent=styles["Normal"],
        fontName="Helvetica", fontSize=8.5, leading=10.5,
        alignment=0, textColor=DARK_TEXT, spaceAfter=0.7 * mm,
    ))
    styles.add(ParagraphStyle(
        name="AcceptanceTitle", parent=styles["Heading2"],
        fontName="Helvetica-Bold", fontSize=10.5, leading=13,
        alignment=0, textColor=DARK_TEAL,
        spaceBefore=1 * mm, spaceAfter=2.5 * mm, keepWithNext=True,
    ))
    return styles


def _employee_details_table(employee_id, name, joining_date, issue_date,
                            designation, department, styles):
    def info_cell(label, value):
        return [
            Paragraph(escape(label.upper()), styles["MetadataLabel"]),
            Paragraph(escape(str(value or "-")), styles["MetadataValue"]),
        ]

    data = [
        [info_cell("Employee ID", employee_id),
         info_cell("Employee Name", name)],
        [info_cell("Date of Joining", joining_date),
         info_cell("Issue Date", issue_date)],
        [info_cell("Designation", designation),
         info_cell("Department", department)],
    ]
    table = Table(data, colWidths=[83 * mm, 83 * mm], hAlign="LEFT")
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.45, LIGHT_GREY),
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


def _signature_table(employee_name, styles):
    if SIGNATURE_FILE.exists():
        signature = Image(
            str(SIGNATURE_FILE), width=28 * mm, height=10 * mm,
            kind="proportional",
        )
    else:
        signature = Spacer(1, 10 * mm)

    company_column = [
        Paragraph("<b>FOR E-TUNES EXPERIENCE MANAGEMENT</b>", styles["Signatory"]),
        Spacer(1, 1.5 * mm),
        signature,
        Paragraph(f"<b>{escape(SIGNATORY_NAME)}</b>", styles["Signatory"]),
        Paragraph(escape(SIGNATORY_ROLE), styles["Signatory"]),
        Paragraph(escape(COMPANY_NAME), styles["Signatory"]),
        Spacer(1, 1 * mm),
        Paragraph(escape(COMPANY_EMAIL), styles["OfferSmall"]),
        Paragraph(escape(COMPANY_PHONE), styles["OfferSmall"]),
        Spacer(1, 1 * mm),
        Paragraph("<b>Authorised Signatory</b>", styles["OfferSmall"]),
        Paragraph("Date: __________________", styles["OfferSmall"]),
    ]
    employee_column = [
        Paragraph("<b>ACCEPTED BY THE EMPLOYEE</b>", styles["Signatory"]),
        Spacer(1, 13 * mm),
        Paragraph("____________________________", styles["OfferSmall"]),
        Paragraph(f"<b>{escape(employee_name)}</b>", styles["OfferSmall"]),
        Paragraph("Employee Signature", styles["OfferSmall"]),
        Spacer(1, 2 * mm),
        Paragraph("Date: __________________", styles["OfferSmall"]),
    ]
    table = Table([[company_column, employee_column]],
                  colWidths=[83 * mm, 83 * mm], hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BOX", (0, 0), (0, 0), 0.5, LIGHT_GREY),
        ("BOX", (1, 0), (1, 0), 0.5, LIGHT_GREY),
        ("BACKGROUND", (0, 0), (-1, -1), PALE_TEAL),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return table


def _merge_letterhead(overlay_file, output_file):
    if not LETTERHEAD_FILE.exists():
        raise FileNotFoundError(
            f"Original Etunes letterhead was not found: {LETTERHEAD_FILE}"
        )

    background_reader = PdfReader(str(LETTERHEAD_FILE))
    overlay_reader = PdfReader(str(overlay_file))
    if not background_reader.pages:
        raise ValueError("The Etunes letterhead PDF contains no pages.")
    if len(overlay_reader.pages) != 2:
        raise ValueError(
            f"Expected a two-page letter overlay, but got "
            f"{len(overlay_reader.pages)} pages. Check the employee details."
        )

    writer = PdfWriter()
    for page_number, overlay_page in enumerate(overlay_reader.pages):
        background_index = min(page_number, len(background_reader.pages) - 1)
        background_page = copy.deepcopy(background_reader.pages[background_index])
        background_page.merge_page(overlay_page)
        writer.add_page(background_page)

    writer.add_metadata({
        "/Title": f"Appointment Letter - {output_file.stem}",
        "/Author": COMPANY_NAME,
    })
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open("wb") as final_pdf:
        writer.write(final_pdf)


def generate(employee, output_path):
    """Generate a two-page Etunes appointment letter.

    `employee` uses the keys passed by the portal's app.py:
    employee_id, name, designation, department, joining_date, issue_date,
    monthly_salary, work_location, email, phone, address.
    """
    employee_id = _value(employee, "employee_id")
    name_raw = _value(employee, "name")
    if not employee_id or not name_raw:
        raise ValueError("Employee ID and employee name are required.")

    designation_raw = _value(employee, "designation") or "As assigned by the company"
    department_raw = _value(employee, "department") or "As assigned by the company"
    location_raw = _value(employee, "work_location") or "As communicated by the company"
    joining_date = _format_date(employee.get("joining_date"))
    issue_date = _format_date(employee.get("issue_date") or date.today())
    monthly_salary_text, salary = _money(employee.get("monthly_salary"))

    name = escape(name_raw)
    designation = escape(designation_raw)
    department = escape(department_raw)
    location = escape(location_raw)

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    overlay_file = output_file.with_name(output_file.stem + "_overlay_temp.pdf")

    styles = _styles()
    story = []

    # PAGE 1: introduction and sections 1-5.
    story.append(Paragraph("LETTER OF APPOINTMENT", styles["OfferTitle"]))
    story.append(_employee_details_table(
        employee_id, name_raw, joining_date, issue_date,
        designation_raw, department_raw, styles,
    ))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(f"Dear {name},", styles["OfferBody"]))
    story.append(Paragraph(
        f"We are pleased to offer you the position of <b>{designation}</b> in the "
        f"<b>{department}</b> department at {escape(COMPANY_NAME)}. Your joining date is "
        f"<b>{escape(joining_date)}</b>, and your work location will be "
        f"<b>{location}</b>.",
        styles["OfferBody"],
    ))

    sections = [
        ("1. Compensation",
         f"Your gross monthly salary will be <b>{monthly_salary_text}</b>, equivalent to "
         f"<b>Rs. {salary * 12:,.2f}</b> over 12 months before applicable deductions. Salary is "
         "scheduled for payment on the <b>15th of each month</b>, subject to payroll processing "
         "and applicable banking holidays."),
        ("2. Probation Period",
         "Your initial probation period will be <b>three months</b> from your joining date. "
         "Your performance, conduct, attendance and suitability will be reviewed. Confirmation "
         "or any extension will be communicated in writing, subject to applicable law."),
        ("3. Working Days and Weekly Off",
         "The normal schedule is six working days followed by one weekly off, according to the "
         "communicated roster and applicable working-hour and weekly-rest requirements. Your "
         "reporting time and weekly-off schedule will be communicated by your manager."),
        ("4. Leave and Holidays",
         "Leave should be requested in advance and approved by your manager, except where "
         "emergencies require otherwise. Festival or other discretionary holidays are subject to "
         "the company's announced holiday calendar and approval rules. Statutory holidays, weekly "
         "rest and leave required by applicable law will be provided as required by law."),
        ("5. Key Roles and Responsibilities",
         "Your responsibilities may include handling customer enquiries, explaining the company's "
         "products or services, generating and following up on leads, coordinating appointments or "
         "site visits, maintaining customer and lead records in the company's CRM or other systems, "
         "preparing reports, supporting sales and business development, and performing other "
         "reasonable duties related to your position."),
        ("6. Medical Insurance Deduction",
         "A sum of <b>Rs. 300 per month</b> is proposed to be deducted from your salary towards "
         "the company's medical insurance arrangement after successful completion of your three-month "
         "probation period. Any deduction will be itemised and applied only where permitted by "
         "applicable law and with any required employee authorisation or consent. Coverage, eligibility, "
         "exclusions and terms will be communicated separately."),
        ("7. Conduct and Confidentiality",
         "You are expected to maintain professional conduct, protect confidential company and client "
         "information, follow reasonable and lawful workplace instructions, and comply with applicable "
         "company policies. Confidential information must not be disclosed or used for unauthorised "
         "purposes during or after employment."),
        ("8. Notice and Separation",
         "Notice requirements during probation and after confirmation, including any applicable notice "
         "period or payment in lieu, will be governed by the written employment policy and applicable "
         "law. The applicable notice period must be confirmed in writing. Final settlement and return "
         "of company property will be handled according to applicable policy and law."),
        ("9. General Conditions",
         "This offer is subject to verification of the information and documents supplied by you and "
         "completion of applicable joining formalities. Changes to these terms must be made in writing "
         "by an authorised company representative. Nothing in this letter overrides applicable employment law."),
    ]

    for index, (heading, body) in enumerate(sections):
        if index == 5:
            story.append(NextPageTemplate("Continuation"))
            story.append(PageBreak())
        story.append(KeepTogether([
            Paragraph(heading, styles["OfferHeading"]),
            Paragraph(body, styles["OfferBody"]),
        ]))
        story.append(Spacer(1, 1.8 * mm))

    # PAGE 2: acceptance and signatures.
    story.append(Spacer(1, 1 * mm))
    story.append(Paragraph(
        "Please review the terms of this offer. By signing below, both parties acknowledge "
        "the offer and the employee's acceptance of its terms.",
        styles["OfferBody"],
    ))
    story.append(Paragraph(
        "OFFER ACCEPTANCE AND AUTHORISATION", styles["AcceptanceTitle"]
    ))
    story.append(Spacer(1, 1 * mm))
    story.append(_signature_table(name_raw, styles))

    page_width, page_height = A4
    content_width = page_width - LEFT_MARGIN - RIGHT_MARGIN
    first_frame = Frame(
        LEFT_MARGIN, BOTTOM_MARGIN, content_width,
        page_height - PAGE1_TOP_MARGIN - BOTTOM_MARGIN,
        id="first_frame", leftPadding=0, rightPadding=0,
        topPadding=0, bottomPadding=0,
    )
    continuation_frame = Frame(
        LEFT_MARGIN, BOTTOM_MARGIN, content_width,
        page_height - PAGE2_TOP_MARGIN - BOTTOM_MARGIN,
        id="continuation_frame", leftPadding=0, rightPadding=0,
        topPadding=0, bottomPadding=0,
    )

    document = BaseDocTemplate(
        str(overlay_file), pagesize=A4,
        leftMargin=LEFT_MARGIN, rightMargin=RIGHT_MARGIN,
        topMargin=PAGE1_TOP_MARGIN, bottomMargin=BOTTOM_MARGIN,
        title=f"Appointment Letter - {name_raw}", author=COMPANY_NAME,
    )
    document.addPageTemplates([
        PageTemplate(id="FirstPage", frames=[first_frame]),
        PageTemplate(id="Continuation", frames=[continuation_frame]),
    ])

    try:
        document.build(story)
        _merge_letterhead(overlay_file, output_file)
    finally:
        if overlay_file.exists():
            overlay_file.unlink()

    return output_file
