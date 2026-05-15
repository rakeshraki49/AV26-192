"""
PedSafe AI — Government Complaint PDF Generator
Generates a formal BBMP Ward Letter (ReportLab A4) for download.
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from io import BytesIO
from datetime import datetime

# BBMP Ward data for the 30 intersections
BBMP_WARD_DATA = {
    'Silk Board Junction':        {'ward': 174, 'zone': 'Bommanahalli',  'commissioner': 'BBMP Commissioner'},
    'Marathahalli Bridge':        {'ward': 84,  'zone': 'Mahadevapura',  'commissioner': 'BBMP Commissioner'},
    'Hebbal Flyover Junction':    {'ward': 5,   'zone': 'Yelahanka',     'commissioner': 'BBMP Commissioner'},
    'Indiranagar 100ft Road':     {'ward': 76,  'zone': 'East',          'commissioner': 'BBMP Commissioner'},
    'Koramangala 80ft Road':      {'ward': 151, 'zone': 'South',         'commissioner': 'BBMP Commissioner'},
    'Whitefield Main Road':       {'ward': 90,  'zone': 'Mahadevapura',  'commissioner': 'BBMP Commissioner'},
    'Electronic City Phase 1':    {'ward': 193, 'zone': 'Bommanahalli',  'commissioner': 'BBMP Commissioner'},
    'MG Road Brigade Junction':   {'ward': 60,  'zone': 'Central',       'commissioner': 'BBMP Commissioner'},
    'Jayanagar 4th Block':        {'ward': 157, 'zone': 'South',         'commissioner': 'BBMP Commissioner'},
    'KR Puram Signal':            {'ward': 27,  'zone': 'East',          'commissioner': 'BBMP Commissioner'},
    'default':                    {'ward': '—', 'zone': 'BBMP',          'commissioner': 'BBMP Commissioner'},
}


def generate_govt_letter_pdf(
    location: str,
    danger_score: float,
    walkability: float,
    applied_fixes: list,
    total_cost: float,      # in crores
    notes: str = '',
) -> bytes:
    """
    Generates a formal BBMP complaint PDF letter.
    Returns raw bytes suitable for st.download_button.
    """
    ward_info = BBMP_WARD_DATA.get(location, BBMP_WARD_DATA['default'])
    today     = datetime.now().strftime('%d %B %Y')
    ref_no    = f"FF/BBMP/{datetime.now().year}/{abs(hash(location)) % 9000 + 1000:04d}"

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        topMargin=20*mm, bottomMargin=20*mm,
        leftMargin=25*mm, rightMargin=25*mm,
    )

    styles  = getSampleStyleSheet()
    normal  = ParagraphStyle('normal',  fontName='Helvetica',      fontSize=10, leading=16, alignment=TA_JUSTIFY)
    bold    = ParagraphStyle('bold',    fontName='Helvetica-Bold',  fontSize=10, leading=16)
    heading = ParagraphStyle('heading', fontName='Helvetica-Bold',  fontSize=13, leading=20, alignment=TA_CENTER)
    small   = ParagraphStyle('small',   fontName='Helvetica',       fontSize=8,  leading=12, textColor=colors.grey)

    score_label = (
        'CRITICAL — Urgent Action Required' if danger_score >= 7 else
        'HIGH RISK — Action Required'       if danger_score >= 5 else
        'MODERATE — Improvement Needed'
    )

    walk_label = (
        'Critical' if walkability < 34 else
        'Moderate' if walkability < 60 else
        'Fair'
    )

    story = [
        Paragraph("BRUHAT BENGALURU MAHANAGARA PALIKE", heading),
        Paragraph("Pedestrian Safety Improvement Request",
                  ParagraphStyle('sub', fontName='Helvetica', fontSize=10, alignment=TA_CENTER, textColor=colors.grey)),
        Spacer(1, 6*mm),
        HRFlowable(width="100%", thickness=1, color=colors.grey),
        Spacer(1, 4*mm),

        Paragraph(f"Ref. No: <b>{ref_no}</b>", normal),
        Paragraph(f"Date: <b>{today}</b>", normal),
        Spacer(1, 4*mm),

        Paragraph("To,", normal),
        Paragraph(f"<b>The {ward_info['commissioner']},</b>", normal),
        Paragraph(f"Ward No. {ward_info['ward']}, {ward_info['zone']} Zone,", normal),
        Paragraph("Bruhat Bengaluru Mahanagara Palike (BBMP),", normal),
        Paragraph("Bengaluru – 560 001.", normal),
        Spacer(1, 5*mm),

        Paragraph(
            f"<b>Sub: Urgent repair and pedestrian safety improvement of "
            f"{location} — reg.</b>", normal),
        Spacer(1, 4*mm),

        Paragraph("Respected Sir/Madam,", normal),
        Spacer(1, 2*mm),

        Paragraph(
            f"I/We, the undersigned citizens, wish to draw your urgent attention to the "
            f"deteriorating pedestrian safety conditions at <b>{location}</b>. "
            f"An independent technical assessment was conducted using the PedSafe AI Urban "
            f"Analytics Platform, which applies IRC:103 (Pedestrian Facility Design), "
            f"IRC SP:118 (Urban Roads), and RPWD Act 2016 standards.",
            normal),
        Spacer(1, 3*mm),

        Paragraph("<b>Assessment Results:</b>", bold),
        Spacer(1, 2*mm),

        Table(
            [
                ['Metric', 'Current Score', 'Status'],
                ['Danger Score',       f'{danger_score:.1f}/10', score_label],
                ['Walkability Index',  f'{walkability:.0f}/100', walk_label],
                ['IRC:103 Compliance', 'Non-compliant' if danger_score >= 7 else 'Partial', '—'],
            ],
            colWidths=[60*mm, 50*mm, 65*mm],
            style=TableStyle([
                ('BACKGROUND',   (0, 0), (-1, 0), colors.HexColor('#1a2a1a')),
                ('TEXTCOLOR',    (0, 0), (-1, 0), colors.HexColor('#6ed89a')),
                ('FONTNAME',     (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE',     (0, 0), (-1, -1), 9),
                ('GRID',         (0, 0), (-1, -1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4f0')]),
                ('VALIGN',       (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING',   (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING',(0, 0), (-1, -1), 4),
            ])
        ),
        Spacer(1, 4*mm),

        Paragraph("<b>Recommended IRC:103-Compliant Improvements:</b>", bold),
        Spacer(1, 2*mm),
    ]

    for i, fix in enumerate(applied_fixes, 1):
        story.append(Paragraph(f"{i}. {fix}", normal))

    story += [
        Spacer(1, 4*mm),
        Paragraph(
            f"<b>Preliminary Cost Estimate:</b> ₹{total_cost:.2f} Crore "
            f"(Class C Estimate ±25%, per IS:1200 / CPWD DSR 2023). "
            f"Detailed engineering blueprint is attached.",
            normal),
        Spacer(1, 3*mm),
    ]

    if notes:
        story += [
            Paragraph(f"<b>Field Notes:</b> {notes}", normal),
            Spacer(1, 3*mm),
        ]

    story += [
        Paragraph(
            "We request your office to kindly inspect the above stretch and initiate "
            "remedial action at the earliest, in the interest of pedestrian safety and "
            "inclusive urban mobility.",
            normal),
        Spacer(1, 6*mm),
        Paragraph("Thanking you,", normal),
        Spacer(1, 2*mm),
        Paragraph("Submitted via PedSafe AI Urban Analytics Platform", bold),
        Paragraph(f"Assessment Reference: {ref_no}", small),
        Spacer(1, 4*mm),
        HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey),
        Spacer(1, 2*mm),
        Paragraph(
            "This letter was generated by PedSafe AI using IRC:103, IRC SP:118, and "
            "RPWD Act 2016 standards. All scores are based on field measurement defaults "
            "per Indian urban road classification. Data sources: OpenStreetMap, "
            "Open-Meteo, MoRTH 2022.",
            small),
    ]

    doc.build(story)
    return buf.getvalue()
