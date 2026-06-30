#!/usr/bin/env python3
"""
Generate German Tax Return 2025 PDF — Mojtaba Niazi
Full report with all deductible items and transaction references.
"""

from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.colors import HexColor, black, white
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT

# Import the calculator
import sys
sys.path.insert(0, str(Path(__file__).parent))
from tax_calculator_2025 import calculate, WORK_EQUIPMENT, GROSS_INCOME, LOHNSTEUER_PAID, SOLI_PAID

# ─── COLORS ─────────────────────────────────────────────────────────────────
DARK_BLUE   = HexColor("#1a2e4a")
MID_BLUE    = HexColor("#2c5282")
LIGHT_BLUE  = HexColor("#ebf4ff")
GREEN       = HexColor("#276749")
GREEN_BG    = HexColor("#f0fff4")
GREY        = HexColor("#718096")
LIGHT_GREY  = HexColor("#f7fafc")
BORDER_GREY = HexColor("#cbd5e0")
RED         = HexColor("#c53030")
ORANGE      = HexColor("#c05621")

W, H = A4

def build_styles():
    base = getSampleStyleSheet()
    def S(name, **kw):
        return ParagraphStyle(name, parent=base["Normal"], **kw)

    return {
        "title":      S("title",     fontSize=20, textColor=white,    leading=26, alignment=TA_CENTER, fontName="Helvetica-Bold"),
        "subtitle":   S("subtitle",  fontSize=11, textColor=LIGHT_BLUE, leading=16, alignment=TA_CENTER, fontName="Helvetica"),
        "h1":         S("h1",        fontSize=13, textColor=white,    leading=18, fontName="Helvetica-Bold"),
        "h2":         S("h2",        fontSize=11, textColor=DARK_BLUE, leading=15, fontName="Helvetica-Bold", spaceBefore=10),
        "h3":         S("h3",        fontSize=9,  textColor=MID_BLUE,  leading=13, fontName="Helvetica-Bold", spaceBefore=6),
        "body":       S("body",      fontSize=8,  textColor=black,    leading=12, fontName="Helvetica"),
        "small":      S("small",     fontSize=7,  textColor=GREY,     leading=10, fontName="Helvetica"),
        "note":       S("note",      fontSize=7.5,textColor=ORANGE,   leading=11, fontName="Helvetica-Oblique"),
        "refund_big": S("refund_big",fontSize=28, textColor=GREEN,    leading=36, alignment=TA_CENTER, fontName="Helvetica-Bold"),
        "refund_lbl": S("refund_lbl",fontSize=11, textColor=GREEN,    leading=16, alignment=TA_CENTER, fontName="Helvetica"),
        "mono":       S("mono",      fontSize=7.5,textColor=black,    leading=11, fontName="Courier"),
        "right":      S("right",     fontSize=8,  textColor=black,    leading=12, fontName="Helvetica", alignment=TA_RIGHT),
    }

def fmt(amount):
    return f"€ {amount:,.2f}"

def txn_table(txns, source_label, styles, col_widths=None):
    """Build a transaction table from a DataFrame."""
    if txns is None or txns.empty:
        return [Paragraph("No transactions found.", styles["small"])]

    date_col    = "Date"
    details_col = "Details"
    has_ref     = "Ref" in txns.columns

    header = ["Date", "Description", "Amount", "Account"]
    if has_ref:
        header = ["Date", "Description", "Ref", "Amount", "Account"]

    rows = [header]
    for _, row in txns.iterrows():
        date    = str(row[date_col])[:10]
        details = str(row[details_col])
        amt     = fmt(row["Amount"])
        ref     = str(row.get("Ref", ""))[:40] if has_ref else None
        if has_ref:
            rows.append([date, details, ref or "—", amt, source_label])
        else:
            rows.append([date, details, amt, source_label])

    if col_widths is None:
        if has_ref:
            col_widths = [2.1*cm, 4.8*cm, 4.0*cm, 2.2*cm, 2.4*cm]
        else:
            col_widths = [2.1*cm, 8.0*cm, 2.2*cm, 2.4*cm]

    ts = TableStyle([
        ("BACKGROUND",  (0,0), (-1,0),  DARK_BLUE),
        ("TEXTCOLOR",   (0,0), (-1,0),  white),
        ("FONTNAME",    (0,0), (-1,0),  "Helvetica-Bold"),
        ("FONTSIZE",    (0,0), (-1,-1), 7),
        ("LEADING",     (0,0), (-1,-1), 9),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [white, LIGHT_GREY]),
        ("GRID",        (0,0), (-1,-1), 0.3, BORDER_GREY),
        ("ALIGN",       (-2,-1),(-2,-1),"RIGHT"),
        ("FONTNAME",    (-2,-1),(-2,-1),"Courier"),
        ("TOPPADDING",  (0,0), (-1,-1), 2),
        ("BOTTOMPADDING",(0,0),(-1,-1), 2),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING",(0,0),(-1,-1), 4),
    ])
    t = Table(rows, colWidths=col_widths, repeatRows=1)
    t.setStyle(ts)
    return [t]

def amount_table(rows_data, styles, total_label=None, total_val=None, highlight_total=False):
    """Two-column label/amount table."""
    table_rows = [[Paragraph(k, styles["body"]), Paragraph(fmt(v), styles["right"])]
                  for k, v in rows_data]
    if total_label is not None:
        table_rows.append([
            Paragraph(f"<b>{total_label}</b>", styles["body"]),
            Paragraph(f"<b>{fmt(total_val)}</b>", styles["right"]),
        ])

    ts_cmds = [
        ("GRID",        (0,0), (-1,-1), 0.3, BORDER_GREY),
        ("ROWBACKGROUNDS",(0,0),(-1,-1),[white, LIGHT_GREY]),
        ("TOPPADDING",  (0,0),(-1,-1), 3),
        ("BOTTOMPADDING",(0,0),(-1,-1), 3),
        ("LEFTPADDING", (0,0),(-1,-1), 5),
        ("RIGHTPADDING",(0,0),(-1,-1), 5),
    ]
    if total_label is not None:
        last = len(table_rows) - 1
        bg = GREEN_BG if highlight_total else LIGHT_BLUE
        ts_cmds += [
            ("BACKGROUND",  (0,last),(-1,last), bg),
            ("LINEABOVE",   (0,last),(-1,last), 1.0, DARK_BLUE),
        ]

    t = Table(table_rows, colWidths=[13.5*cm, 3.0*cm])
    t.setStyle(TableStyle(ts_cmds))
    return t

def section_header(text, styles, color=MID_BLUE):
    data = [[Paragraph(text, styles["h1"])]]
    t = Table(data, colWidths=[16.5*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0),(-1,-1), color),
        ("TOPPADDING", (0,0),(-1,-1), 6),
        ("BOTTOMPADDING",(0,0),(-1,-1), 6),
        ("LEFTPADDING", (0,0),(-1,-1), 10),
        ("RIGHTPADDING",(0,0),(-1,-1), 10),
    ]))
    return t

def build_pdf(data_dir, output_path):
    styles = build_styles()

    # Run all three scenarios
    results = {}
    for key in ("homeoffice_pauschale", "arbeitszimmer_20", "arbeitszimmer_25"):
        r = calculate(data_dir, key)
        r["phone_work"] = round(r["phone_total"] * 0.20, 2)
        results[key] = r

    best = results["arbeitszimmer_25"]   # highest refund

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=1.8*cm, rightMargin=1.8*cm,
        topMargin=1.5*cm,  bottomMargin=1.5*cm,
    )

    story = []
    SP = lambda n=6: Spacer(1, n)
    HR = lambda: HRFlowable(width="100%", thickness=0.5, color=BORDER_GREY, spaceAfter=4, spaceBefore=4)

    # ══ COVER ══════════════════════════════════════════════════════
    cover_data = [[
        Paragraph("GERMAN TAX RETURN 2025", styles["title"]),
        Paragraph("Einkommensteuererklärung 2025", styles["subtitle"]),
        Spacer(1, 8),
        Paragraph("Mojtaba Niazi Khalilabad", ParagraphStyle("cn", parent=styles["subtitle"], fontSize=13, textColor=white, fontName="Helvetica-Bold")),
        Paragraph("Kommandantenstr 79 · 10117 Berlin", styles["subtitle"]),
        Paragraph("Steuerklasse 3 · Splitting-Tarif", styles["subtitle"]),
    ]]
    cover = Table([[col] for col in cover_data[0]], colWidths=[16.5*cm])
    cover.setStyle(TableStyle([
        ("BACKGROUND", (0,0),(-1,-1), DARK_BLUE),
        ("TOPPADDING", (0,0),(-1,-1), 18),
        ("BOTTOMPADDING",(0,0),(-1,-1), 18),
        ("LEFTPADDING", (0,0),(-1,-1), 20),
        ("RIGHTPADDING",(0,0),(-1,-1), 20),
    ]))
    story.append(cover)
    story.append(SP(16))

    # ══ EXPECTED REFUND BOX ════════════════════════════════════════
    refund_data = [
        [Paragraph("EXPECTED TAX REFUND", styles["refund_lbl"])],
        [Paragraph(f"€ {best['refund']:,.2f}", styles["refund_big"])],
        [Paragraph("Best scenario: Arbeitszimmer 25% of apartment", styles["refund_lbl"])],
        [Spacer(1, 4)],
        [Paragraph(f"Scenario A – Homeoffice-Pauschale:   € {results['homeoffice_pauschale']['refund']:,.2f}", styles["body"])],
        [Paragraph(f"Scenario B – Arbeitszimmer 20%:        € {results['arbeitszimmer_20']['refund']:,.2f}", styles["body"])],
        [Paragraph(f"Scenario C – Arbeitszimmer 25%:        € {best['refund']:,.2f}  ← RECOMMENDED", ParagraphStyle("rb", parent=styles["body"], textColor=GREEN, fontName="Helvetica-Bold"))],
    ]
    refund_box = Table(refund_data, colWidths=[16.5*cm])
    refund_box.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,-1), GREEN_BG),
        ("BOX",           (0,0),(-1,-1), 1.5, GREEN),
        ("TOPPADDING",    (0,0),(-1,-1), 8),
        ("BOTTOMPADDING", (0,0),(-1,-1), 8),
        ("LEFTPADDING",   (0,0),(-1,-1), 20),
        ("RIGHTPADDING",  (0,0),(-1,-1), 20),
        ("ALIGN",         (0,0),(-1,2),  "CENTER"),
    ]))
    story.append(refund_box)
    story.append(SP(14))

    # ══ LOHNSTEUERBESCHEINIGUNG ════════════════════════════════════
    story.append(section_header("LOHNSTEUERBESCHEINIGUNG — Lucid Genomics GmbH 2025", styles))
    story.append(SP(6))
    story.append(amount_table([
        ("Bruttoarbeitslohn (Gross income, Line 3)",       GROSS_INCOME),
        ("Einbehaltene Lohnsteuer (withheld, Line 4)",     LOHNSTEUER_PAID),
        ("Solidaritätszuschlag (withheld, Line 5)",        SOLI_PAID),
        ("Rentenversicherung AN (Line 23a)",               6789.00),
        ("Krankenversicherung (Line 25)",                  5639.28),
        ("Pflegeversicherung (Line 26)",                   1587.60),
        ("Arbeitslosenversicherung (Line 27)",             948.96),
    ], styles))
    story.append(SP(14))

    # ══ WERBUNGSKOSTEN DETAIL ══════════════════════════════════════
    story.append(section_header("WERBUNGSKOSTEN — DETAILED TRANSACTIONS", styles))
    story.append(SP(8))

    # 1. Work Equipment
    story.append(KeepTogether([
        Paragraph("1. Work Equipment (Arbeitsmittel)", styles["h2"]),
        Paragraph("BMF 26.02.2021: computers/peripherals → 1-year useful life → 100% deductible in purchase year", styles["note"]),
        SP(4),
    ]))
    eq_rows = [[
        Paragraph("<b>Item</b>", styles["small"]),
        Paragraph("<b>Invoice File</b>", styles["small"]),
        Paragraph("<b>Date</b>", styles["small"]),
        Paragraph("<b>Amount</b>", styles["small"]),
    ]]
    for desc, amt in WORK_EQUIPMENT.items():
        parts = desc.split()
        # parse: "Name (Brand) file.pdf DD.MM.YYYY"
        item_name = " ".join(parts[:2]) if len(parts) > 2 else parts[0]
        file_name = next((p for p in parts if ".pdf" in p), "")
        date_str  = next((p for p in parts if "." in p and len(p) == 10), "")
        eq_rows.append([
            Paragraph(item_name, styles["mono"]),
            Paragraph(file_name, styles["mono"]),
            Paragraph(date_str, styles["mono"]),
            Paragraph(fmt(amt), ParagraphStyle("mr", parent=styles["mono"], alignment=TA_RIGHT)),
        ])
    eq_rows.append([
        Paragraph("<b>TOTAL</b>", styles["small"]),
        Paragraph("", styles["small"]),
        Paragraph("", styles["small"]),
        Paragraph(f"<b>{fmt(sum(WORK_EQUIPMENT.values()))}</b>", ParagraphStyle("mr", parent=styles["small"], alignment=TA_RIGHT)),
    ])
    eq_t = Table(eq_rows, colWidths=[5.5*cm, 4.5*cm, 2.8*cm, 2.7*cm])
    eq_t.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,0),  DARK_BLUE),
        ("TEXTCOLOR",     (0,0),(-1,0),  white),
        ("ROWBACKGROUNDS",(0,1),(-1,-2), [white, LIGHT_GREY]),
        ("BACKGROUND",    (0,-1),(-1,-1),LIGHT_BLUE),
        ("GRID",          (0,0),(-1,-1), 0.3, BORDER_GREY),
        ("FONTSIZE",      (0,0),(-1,-1), 7.5),
        ("LEADING",       (0,0),(-1,-1), 10),
        ("TOPPADDING",    (0,0),(-1,-1), 3),
        ("BOTTOMPADDING", (0,0),(-1,-1), 3),
        ("LEFTPADDING",   (0,0),(-1,-1), 5),
        ("RIGHTPADDING",  (0,0),(-1,-1), 5),
        ("ALIGN",         (-1,0),(-1,-1),"RIGHT"),
    ]))
    story.append(eq_t)
    story.append(SP(10))

    # 2. iPhone via Zinia
    story.append(KeepTogether([
        Paragraph("2. iPhone — Zinia Installments (N26)", styles["h2"]),
        Paragraph(f"BMF 2021: smartphone = 1-yr useful life. Total paid in 2025: {fmt(best['iphone_zinia_total'])} × 50% work use = {fmt(best['iphone_deductible'])}", styles["note"]),
        SP(4),
    ] + txn_table(best["iphone_txns"], "N26", styles,
                  col_widths=[2.1*cm, 5.0*cm, 4.5*cm, 2.2*cm, 2.2*cm])))
    story.append(SP(10))

    # 3. OpenAI
    story.append(KeepTogether([
        Paragraph("3. OpenAI ChatGPT Plus — Jan to Dec 2025", styles["h2"]),
        Paragraph("Work AI tool. 12 monthly payments from Revolut main account.", styles["note"]),
        SP(4),
    ] + txn_table(best["openai_txns"], "Revolut-main", styles)))
    story.append(SP(10))

    # 4. Cursor IDE
    story.append(Paragraph("4. Cursor IDE — Jun to Dec 2025", styles["h2"]))
    story.append(Paragraph("Paid from Revolut main. Employer reimbursements treated as passing through gross salary → full amount deductible.", styles["note"]))
    story.append(SP(4))
    story.append(Paragraph("Paid (Revolut main):", styles["h3"]))
    for el in txn_table(best["cursor_paid_txns"], "Revolut-main", styles):
        story.append(el)
    story.append(SP(4))
    story.append(Paragraph("Reimbursed by Lucid Genomics GmbH (N26):", styles["h3"]))
    for el in txn_table(best["cursor_reimb_txns"], "N26", styles,
                        col_widths=[2.1*cm, 4.5*cm, 4.8*cm, 2.2*cm, 2.2*cm]):
        story.append(el)
    story.append(SP(4))
    story.append(amount_table([
        ("Cursor gross paid (Revolut)", best["cursor_gross"]),
        ("Reimbursed by Lucid (N26)", best["cursor_reimbursed"]),
    ], styles, total_label="Deductible (full gross)", total_val=best["cursor_deductible"]))
    story.append(SP(10))

    # 5. Barcelona Bootcamp Flights
    story.append(KeepTogether([
        Paragraph("5. Barcelona Bootcamp Flights — Reisekosten", styles["h2"]),
        Paragraph("Company bootcamp travel reimbursed by Lucid via N26. Deductible as Reisekosten (§9 Abs.1 Nr.4a EStG).", styles["note"]),
        SP(4),
    ] + txn_table(best["barcelona_txns"], "N26", styles,
                  col_widths=[2.1*cm, 4.5*cm, 5.0*cm, 2.2*cm, 2.2*cm])))
    story.append(SP(10))

    # 6. Language Courses
    story.append(KeepTogether([
        Paragraph("6. German Language Courses (Fortbildung)", styles["h2"]),
        Paragraph("Die Neue Schule (Mar + May deposit) + DeutschAkademie (Oct). Deductible as Fortbildungskosten for foreign employees.", styles["note"]),
        SP(4),
    ] + txn_table(best["course_txns"], "Revolut", styles)))
    story.append(SP(10))

    # 7. Taxfix
    story.append(KeepTogether([
        Paragraph("7. Taxfix — Tax Preparation Software", styles["h2"]),
        Paragraph("50% attributed to Anlage N (employment income section) → deductible Werbungskosten.", styles["note"]),
        SP(4),
    ] + txn_table(best["taxfix_txns"], "N26", styles,
                  col_widths=[2.1*cm, 4.0*cm, 5.0*cm, 2.2*cm, 2.2*cm])))
    story.append(amount_table([("Taxfix total", best["taxfix_total"])], styles,
                               total_label="50% deductible (Anlage N)", total_val=best["taxfix_wk"]))
    story.append(SP(10))

    # 8. BVG (Scenario A only note)
    story.append(Paragraph("8. BVG Public Transport (Scenario A — Homeoffice-Pauschale)", styles["h2"]))
    story.append(Paragraph("Not claimed in Scenarios B/C (Arbeitszimmer = first workplace, commuting deduction not applicable on same days).", styles["note"]))
    story.append(SP(4))
    for el in txn_table(best["bvg_txns"], "Revolut-main", styles):
        story.append(el)
    story.append(SP(4))
    story.append(amount_table([("Annual BVG total", best["annual_bvg"])], styles,
                               total_label="Deductible (Scenario A only)", total_val=best["annual_bvg"]))
    story.append(SP(10))

    # 9. Phone
    story.append(KeepTogether([
        Paragraph("9. Phone — Drillisch (2 SIM plans, 20% work)", styles["h2"]),
        Paragraph("Two Drillisch plans paid from Revolut main. Standard 20% work-use split without detailed log.", styles["note"]),
        SP(4),
    ] + txn_table(best["phone_txns"], "Revolut-main", styles)))
    story.append(amount_table([
        ("Annual Drillisch total", best["phone_total"]),
    ], styles, total_label="20% work deductible", total_val=best["phone_work"]))
    story.append(SP(14))

    # ══ SCENARIO SUMMARIES ════════════════════════════════════════
    story.append(section_header("SCENARIO COMPARISON — TAX CALCULATION", styles))
    story.append(SP(8))

    scen_labels = {
        "homeoffice_pauschale": "Scenario A: Homeoffice-Pauschale",
        "arbeitszimmer_20":     "Scenario B: Arbeitszimmer 20%",
        "arbeitszimmer_25":     "Scenario C: Arbeitszimmer 25%  ★ BEST",
    }

    for key, label in scen_labels.items():
        r = results[key]
        is_best = key == "arbeitszimmer_25"
        hdr_color = GREEN if is_best else MID_BLUE

        story.append(Paragraph(label, ParagraphStyle(
            "sh", parent=styles["h2"],
            textColor=white if is_best else white,
            backColor=hdr_color, borderPad=4,
        )))
        story.append(SP(4))

        wk_rows = list(r["wk_items"].items())
        story.append(amount_table(
            wk_rows,
            styles,
            total_label="Total Werbungskosten used",
            total_val=r["used_wk"],
        ))
        story.append(SP(4))
        story.append(amount_table([
            ("Gross income",                          GROSS_INCOME),
            ("– Werbungskosten",                      -r["used_wk"]),
            ("= Einkünfte",                           r["einkuenfte"]),
            ("– Sonderausgaben (RV + KV/PV)",         -r["total_sonderausgaben"]),
            ("= Zu versteuerndes Einkommen (zvE)",    r["zve_mojtaba"]),
            ("Einkommensteuer due (Splitting-Tarif)", r["income_tax"]),
            ("Solidaritätszuschlag due",              r["soli"]),
            ("Total tax due",                         r["total_due"]),
            ("Lohnsteuer already withheld",           LOHNSTEUER_PAID),
        ], styles,
            total_label="EXPECTED REFUND" if r["refund"] >= 0 else "ADDITIONAL PAYMENT",
            total_val=r["refund"],
            highlight_total=True,
        ))
        story.append(SP(12))

    # ══ FOOTER NOTE ═══════════════════════════════════════════════
    story.append(HR())
    story.append(Paragraph(
        "Filing deadline: 31 July 2026  ·  File via: elster.de (free, official)  ·  "
        "Document generated from Revolut (main + secondary) and N26 bank statements + invoices",
        ParagraphStyle("foot", parent=styles["small"], alignment=TA_CENTER, textColor=GREY)
    ))

    doc.build(story)
    print(f"PDF saved: {output_path}")


if __name__ == "__main__":
    DATA_DIR   = Path(__file__).parent
    OUTPUT_PDF = DATA_DIR / "tax_return_2025_mojtaba_niazi.pdf"
    build_pdf(str(DATA_DIR), str(OUTPUT_PDF))
