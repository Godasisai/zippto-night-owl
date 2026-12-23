"""
Zippto Night Owl — Report & PDF Generator
Creates:
  1. reports/zippto_night_owl_report.pdf (Page 1 = standalone 1-page CFO Memo; Pages 2+ = full M1-M7 + 12 Qs + Bonus)
  2. reports/zippto_night_owl_report.md
  3. reports/cfo_memo.md
  4. reports/submission_copy.md
"""
import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
REPORTS.mkdir(parents=True, exist_ok=True)


def inr(x: float, dec: int = 2) -> str:
    sign = "-" if x < 0 else ""
    return f"{sign}Rs. {abs(x):,.{dec}f}"


def inr_short(x: float) -> str:
    sign = "-" if x < 0 else ""
    v = abs(x)
    if v >= 1e7:
        return f"{sign}Rs. {v/1e7:.2f} Cr"
    if v >= 1e5:
        return f"{sign}Rs. {v/1e5:.2f} L"
    return f"{sign}Rs. {v:,.0f}"


def build_pdf(dq, q12, ar, store_ue, weekly_nov):
    pdf_path = REPORTS / "zippto_night_owl_report.pdf"
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=13 * mm,
        bottomMargin=13 * mm,
        title="Zippto Night Owl Analysis & CFO Memo",
        author="SAI — India AI Open Round 2",
    )

    NAVY = colors.HexColor("#0F172A")
    SLATE = colors.HexColor("#334155")
    MUTED = colors.HexColor("#64748B")
    GREEN = colors.HexColor("#047857")
    RED = colors.HexColor("#B91C1C")
    LIGHT_BG = colors.HexColor("#F1F5F9")
    ACCENT_BG = colors.HexColor("#ECFDF5")
    WARN_BG = colors.HexColor("#FEF2F2")
    BLUE = colors.HexColor("#0284C7")
    BORDER = colors.HexColor("#CBD5E1")

    styles = getSampleStyleSheet()
    s_title = ParagraphStyle("Title2", parent=styles["Heading1"], fontSize=18, textColor=NAVY, spaceAfter=2, leading=21, fontName="Helvetica-Bold")
    s_kicker = ParagraphStyle("Kicker", fontSize=8, textColor=BLUE, fontName="Helvetica-Bold", spaceAfter=2, letterSpacing=1)
    s_sub = ParagraphStyle("Sub", fontSize=9, textColor=MUTED, spaceAfter=6, leading=12)
    s_h1 = ParagraphStyle("H1", fontSize=13, textColor=NAVY, fontName="Helvetica-Bold", spaceBefore=10, spaceAfter=4, leading=16)
    s_h2 = ParagraphStyle("H2", fontSize=10, textColor=NAVY, fontName="Helvetica-Bold", spaceBefore=7, spaceAfter=3, leading=13)
    s_body = ParagraphStyle("Body", fontSize=8.5, textColor=SLATE, leading=12, spaceAfter=4)
    s_small = ParagraphStyle("Small", fontSize=7.5, textColor=MUTED, leading=10, spaceAfter=3)
    s_bullet = ParagraphStyle("Bullet", fontSize=8.5, textColor=SLATE, leading=11.8, leftIndent=11, firstLineIndent=-7, spaceAfter=3)
    s_code = ParagraphStyle("Code", fontName="Courier", fontSize=6.2, textColor=colors.HexColor("#1E293B"), leading=7.8, backColor=LIGHT_BG, borderPadding=4)
    s_decision = ParagraphStyle("Dec", fontSize=9.2, textColor=colors.HexColor("#064E3B"), fontName="Helvetica-Bold", leading=12.5)
    s_cell = ParagraphStyle("Cell", fontSize=7.2, textColor=SLATE, leading=9.2)
    s_cell_b = ParagraphStyle("CellB", fontSize=7.2, textColor=NAVY, fontName="Helvetica-Bold", leading=9.2)

    def make_table(data, col_widths, header_bg=NAVY, align_right_cols=None):
        align_right_cols = align_right_cols or set()
        t = Table(data, colWidths=col_widths, repeatRows=1)
        cmds = [
            ("BACKGROUND", (0, 0), (-1, 0), header_bg),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 7.3),
            ("FONTSIZE", (0, 1), (-1, -1), 7.2),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
            ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ]
        for c in align_right_cols:
            cmds.append(("ALIGN", (c, 1), (c, -1), "RIGHT"))
            cmds.append(("ALIGN", (c, 0), (c, 0), "RIGHT"))
        t.setStyle(TableStyle(cmds))
        return t

    story = []

    # ==================================================================
    # PAGE 1: STANDALONE 1-PAGE CFO MEMO (M6)
    # ==================================================================
    story.append(Paragraph("INDIA AI OPEN · ROUND 2 · EXECUTIVE DECISION MEMO (M6)", s_kicker))
    story.append(Paragraph("Zippto Night Owl: Stop Subsidising, Focus on Core Cities", s_title))
    story.append(Paragraph("<b>To:</b> CFO &amp; Growth Lead &nbsp;|&nbsp; <b>From:</b> SAI (Data Analyst, Build Track) &nbsp;|&nbsp; <b>Period:</b> 28 Sep – 22 Nov 2026 (Weeks 9–16, IST) &nbsp;|&nbsp; <b>Data:</b> 316,981 clean delivered orders", s_sub))
    story.append(HRFlowable(width="100%", thickness=1.2, color=NAVY, spaceAfter=6))

    # Decision box
    dec_box = Table(
        [[Paragraph(
            "DECISION: DO NOT SHUT DOWN NIGHT OWL — RESTRUCTURE IT IMMEDIATELY.<br/>"
            "(1) End the free-delivery promo (restore Rs. 25 fee for all users) effective immediately.  "
            "(2) Keep all 8 night stores running in Bengaluru &amp; Mumbai.  "
            "(3) Pause night operations in Gurugram &amp; Hyderabad (or pilot consolidating 4 to 2 stores each). "
            "Net impact: swing Night Owl from -Rs. 6.32 L loss to +Rs. 69.3 K profit per 8 weeks (+Rs. 7.01 L swing, ~+Rs. 45.6 L annualised).",
            s_decision,
        )]],
        colWidths=[182 * mm],
    )
    dec_box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), ACCENT_BG),
        ("BOX", (0, 0), (-1, -1), 1, GREEN),
        ("LINEBEFORE", (0, 0), (0, -1), 4, GREEN),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(dec_box)
    story.append(Spacer(1, 6))

    # KPI strip
    kpi_strip = Table(
        [
            [
                Paragraph("<b>-Rs. 21.52 / ord</b><br/><font size='6.8' color='#64748B'>Night CM (-Rs. 6.32 L / 8 wk)</font>", s_cell),
                Paragraph("<b>+Rs. 48.71 / ord</b><br/><font size='6.8' color='#64748B'>Variable CM pre-store cost</font>", s_cell),
                Paragraph("<b>83.8% of Loss</b><br/><font size='6.8' color='#64748B'>From HYD + GUR alone</font>", s_cell),
                Paragraph("<b>-0.03% (p=0.99)</b><br/><font size='6.8' color='#64748B'>Week 16 free-del lift</font>", s_cell),
                Paragraph("<b>+0.03 ord (p=0.28)</b><br/><font size='6.8' color='#64748B'>Daytime halo ITT effect</font>", s_cell),
            ]
        ],
        colWidths=[36.4 * mm] * 5,
    )
    kpi_strip.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(kpi_strip)
    story.append(Spacer(1, 6))

    story.append(Paragraph("Three Pieces of Evidence", s_h2))
    story.append(Paragraph(
        "<b>1. Night orders are variable-positive — fixed store-night costs and two low-density cities create the loss.</b> "
        "Every night order earns <b>+Rs. 48.71</b> before fixed store costs (+Rs. 61.99 with the Rs. 25 fee; +Rs. 37.26 with free delivery). "
        "Fixed night-store costs total <b>Rs. 20.61 L</b> (Rs. 2,300 x 16 stores x 56 nights = Rs. 70.23/order), pushing overall CM to <b>-Rs. 21.52/order</b> "
        "(vs. +Rs. 97.17/order daytime). Hyderabad (<b>-Rs. 52.14/ord</b>, 22.6 orders/store-night) and Gurugram (<b>-Rs. 50.65/ord</b>, 23.4) drive "
        "<b>Rs. 5.29 L (83.8%)</b> of total night losses, whereas Bengaluru (<b>-Rs. 1.77/ord</b>, 45.0) and Mumbai (<b>-Rs. 9.41/ord</b>, 40.1) are nearly breakeven "
        "and already clear the 37.1 orders/store-night breakeven under the Rs. 25 fee.",
        s_bullet,
    ))
    story.append(Paragraph(
        "<b>2. The free-delivery experiment looks good pooled (+14.85%), but completely decayed to zero and burned cash.</b> "
        "Randomisation passed cleanly (SRM p = 0.34; pre-launch orders, GMV, tenure, and city all balanced). However, the weekly lift collapsed from "
        "<b>+36.6% in W9</b> to +27.2% (W10), +12.0% (W11), +14.4% (W12), +10.2% (W13), +12.5% (W14), +7.5% (W15, p = 0.062), and "
        "<b>-0.03% in W16 (p = 0.994)</b> — a significant decay slope of <b>-4.26 pp/week (R² = 0.815, p = 0.0022)</b>. Worse, AOV stayed flat "
        "(+Rs. 0.99, p = 0.71) and conversion stayed flat (+0.35 pp, p = 0.38); the pooled lift came from repeat frequency among existing converters "
        "while forfeiting Rs. 25/order. Free delivery destroyed <b>-Rs. 129.20 in CM per incremental order</b> (-Rs. 2.63 L pre-store total).",
        s_bullet,
    ))
    story.append(Paragraph(
        "<b>3. Growth's 'daytime habit / halo' hypothesis is not supported by the data.</b> "
        "After controlling for pre-launch activity, night users show <b>no incremental daytime ordering</b>: "
        "naive post-launch day orders are virtually identical (3.439 vs 3.437, p = 0.96), within-user DiD change is slightly negative (-0.053 orders, p = 0.089), "
        "and the randomised experiment ITT effect on daytime orders is statistically indistinguishable from zero (+0.033 orders/user, p = 0.275). "
        "Night adoption is flat (~21–22%) across all pre-launch order-frequency tiers. Therefore, Night Owl cannot be justified as a loss-leader for daytime demand.",
        s_bullet,
    ))

    story.append(Paragraph("8-Week Strategic Scenarios (Post-Launch Baseline)", s_h2))
    sc_data = [["Scenario", "8-Wk Orders", "Fixed Store Cost", "8-Wk Total CM", "CM / Order"]]
    for sc in ar["unit_economics"]["scenarios"]:
        sc_data.append([
            sc["scenario"].replace("₹", "Rs. "),
            f"{sc['orders_8wk']:,}",
            inr_short(sc["store_cost_8wk"]),
            inr_short(sc["cm_8wk_inr"]),
            inr(sc["cm_per_order_inr"]),
        ])
    story.append(make_table(sc_data, [82 * mm, 24 * mm, 27 * mm, 26 * mm, 23 * mm], align_right_cols={1, 2, 3, 4}))
    story.append(Spacer(1, 5))

    story.append(Paragraph("Key Risks &amp; Mitigations", s_h2))
    risk_data = [
        [Paragraph("<b>Risk</b>", s_cell_b), Paragraph("<b>Why It Matters</b>", s_cell_b), Paragraph("<b>Mitigation / Guardrail</b>", s_cell_b)],
        [
            Paragraph("Churn from removing free delivery", s_cell),
            Paragraph("88.1% repeat rate in free-delivery arm vs 83.3% in control (-4.9 pp gap); ending promo could trigger short-term dip.", s_cell),
            Paragraph("Communicate 1-week notice; test targeted Rs. 35 fee or minimum-basket waiver (e.g. Rs. 499+) instead of blanket subsidy.", s_cell),
        ],
        [
            Paragraph("Consolidation SLA / radius stretch", s_cell),
            Paragraph("Night orders are already 3.39 min slower than day (12.51 vs 9.12 min), masked by a 15-min SLA vs 10-min day.", s_cell),
            Paragraph("If piloting 4 to 2 stores in GUR/HYD instead of pausing, monitor 15-min SLA (&gt;=75% on-time) and refund rate (&lt;=3.0%).", s_cell),
        ],
        [
            Paragraph("Refund cost assumption sensitivity", s_cell),
            Paragraph("Cost sheet omits refunds from net revenue; night refund rate is 50% higher (2.72% vs 1.81% GMV; 4.62% vs 2.99% orders).", s_cell),
            Paragraph("At 22% refund margin loss, CM drops -Rs. 2.84/ord; if Zippto absorbs 100%, night turns -Rs. 34.44/ord. Audit spoilage causes.", s_cell),
        ],
        [
            Paragraph("Short 8-week horizon &amp; spillover", s_cell),
            Paragraph("SUTVA violation possible if shared night riders slow down both arms; post-novelty trend slopes -1.05 orders/day.", s_cell),
            Paragraph("Forecast projects BLR (39.7/store-night) &amp; MUM (37.9) hovering near breakeven (37.1). Re-evaluate monthly against Rs. 35 fee option.", s_cell),
        ],
    ]
    story.append(make_table(risk_data, [42 * mm, 68 * mm, 72 * mm]))
    story.append(Spacer(1, 5))

    story.append(Paragraph("<b>Immediate 30-Day Action Plan:</b>  (1) Day 1: Sunset free-delivery experiment; revert all users to Rs. 25 night fee.  "
                           "(2) Day 7: Pause 4 HYD &amp; 4 GUR night stores (or test 2 consolidated hubs each if strategic market presence is required).  "
                           "(3) Day 14: Launch a 4-week Rs. 35 vs Rs. 25 fee elasticity test in BLR &amp; MUM (upside: +Rs. 1.83 L/8 wk at 5% volume drop).  "
                           "(4) Ongoing: Audit why night refund incidence is 1.55x day (4.62% vs 2.99%) and track SLA on actual minutes, not promised buffer.", s_body))
    story.append(Spacer(1, 4))
    story.append(Paragraph("Full technical appendix follows: Data Quality Audit (M1), Unit Economics (M2), All 12 Business Questions &amp; SQL (M3), Experiment Readout (M4), AI Judgment (M7), Halo &amp; 4-Week Forecast (Bonus).", s_small))

    # ==================================================================
    # PAGE 2: M1 DATA QUALITY + M2 UNIT ECONOMICS
    # ==================================================================
    story.append(PageBreak())
    story.append(Paragraph("SECTION 1 · DATA QUALITY AUDIT (M1)", s_kicker))
    story.append(Paragraph("Reconciliation Funnel &amp; Planted Issues Fixed", s_h1))
    story.append(Paragraph(
        f"Every issue in the 340,249 raw order rows was profiled, fixed deterministically in Python/SQL, and cross-checked with foreign-key and row-sum assertions. "
        f"Final clean delivered base: <b>{dq['clean_delivered_orders']:,} orders</b> ({dq['clean_delivered_pre_launch']:,} pre-launch W1–W8; {dq['clean_delivered_post_launch']:,} post-launch W9–W16: "
        f"{dq['clean_delivered_post_night']:,} night, {dq['clean_delivered_post_day']:,} day).",
        s_body,
    ))

    dq_rows = [
        ["Pipeline Stage / Data Issue", "Rows Affected", "Before", "After", "Fix Applied"],
        ["Raw orders.csv ingested", "—", f"{dq['raw_rows']:,}", f"{dq['raw_rows']:,}", "Loaded all string IDs & raw timestamps intact"],
        ["Duplicate order_id rows", f"{dq['duplicate_order_id_rows_removed']:,} ({dq['exact_duplicate_rows']:,} exact + {dq['non_exact_cross_system_dups']:,} cross-sys)", f"{dq['raw_rows']:,}", f"{dq['rows_after_dedup']:,}", "Normalize city + TZ first; dedup by order_id (prefer app)"],
        ["UTC vs IST mixed timestamps", f"{dq['utc_raw_rows']:,} legacy_pos ('Z') rows", "17,710 night/day flips", "0 flips", "Convert UTC to IST (+05:30); 7,504 false night, 10,206 missed"],
        ["City spelling variants (13 -> 4)", f"{dq['non_canonical_city_raw_rows']:,} non-canonical rows", "13 variants", "4 cities", "Trim/lowercase map (Bangalore/BLR, Bombay, Gurgaon, Hyd)"],
        ["QA test orders (is_test=True)", f"{dq['raw_test_rows']:,} raw ({dq['dedup_test_rows_removed']:,} unique, C_TEST_QA)", f"{dq['rows_after_dedup']:,}", f"{dq['rows_after_test_removal']:,}", "Excluded all is_test=True (GMV=Rs. 1; cleared 171 disc>GMV)"],
        ["Refunds as separate '-R' rows", f"{dq['dedup_refund_rows_linked']:,} unique negative rows", "Separate rows (+6h)", "Linked 1:1", "Joined via base order_id; prevents double count & hr 4-5 leak"],
        ["Cancelled orders excluded", f"{dq['cancelled_rows_excluded']:,} non-test cancelled rows", f"{dq['non_refund_rows']:,}", f"{dq['clean_delivered_orders']:,}", "Filtered to DELIVERED per brief (0 refunds on cancelled)"],
        ["Empty store-night cost grid", f"{dq['total_store_nights']} store-nights ({dq['empty_store_nights']} empty)", "Orders only", "Full 16x56 grid", "All 16 night-enabled stores x 56 nights @ Rs. 2,300 = Rs. 20.61 L"],
    ]
    story.append(make_table(dq_rows, [41 * mm, 42 * mm, 24 * mm, 22 * mm, 53 * mm]))
    story.append(Spacer(1, 5))
    story.append(Paragraph("<b>City spelling variants fixed:</b> Bengaluru (80,300), bengaluru  (11,624), Bangalore (11,578), BLR (11,501); Mumbai (72,839), Bombay (15,687), mumbai (15,577); Gurugram (42,640), Gurgaon (9,228), gurugram (9,088); Hyderabad (42,111), hyderabad  (9,041), Hyd (9,035). All 42,000 customers &amp; experiment assignments joined with 0 orphans.", s_small))

    story.append(Paragraph("SECTION 2 · UNIT ECONOMICS (M2)", s_kicker))
    story.append(Paragraph("Contribution Margin Build-Up by Hour Band &amp; City (Post-Launch)", s_h1))
    hb_tbl = [["Hour Band (IST)", "Orders", "AOV", "Net Rev", "Rider", "Pkg", "Store", "CM Pre-Store", "CM / Order", "On-Time %"]]
    for row in ar["unit_economics"]["hour_band"]:
        hb_tbl.append([
            row["hour_band"],
            f"{row['orders']:,}",
            f"Rs.{row['aov_gmv']:.1f}",
            f"Rs.{row['net_rev_per_order']:.1f}",
            f"Rs.{row['rider_per_order']:.0f}",
            f"Rs.{row['pkg_per_order']:.0f}",
            f"Rs.{row['store_per_order']:.1f}",
            f"Rs.{row['cm_before_store_per_order']:.2f}",
            f"Rs.{row['cm_per_order']:.2f}",
            f"{row['on_time_pct']:.1f}%",
        ])
    story.append(make_table(hb_tbl, [31 * mm, 16 * mm, 16 * mm, 16 * mm, 13 * mm, 11 * mm, 14 * mm, 21 * mm, 20 * mm, 24 * mm], align_right_cols={1,2,3,4,5,6,7,8,9}))
    story.append(Spacer(1, 5))

    story.append(Paragraph("Night Economics by City (incl. Fixed Night-Store Cost)", s_h2))
    cn_tbl = [["City", "Night Orders", "Ord/Store-Nt", "BE Ord/Nt", "CM Pre-Store", "Store/Ord", "CM / Order", "Total 8-Wk CM"]]
    for row in ar["unit_economics"]["city_period"]:
        if row["is_night"] == 1:
            cn_tbl.append([
                row["city"],
                f"{row['orders']:,}",
                f"{row['orders_per_store_night']:.1f}",
                f"{row['breakeven_orders_per_store_night']:.1f}",
                f"Rs.{row['cm_before_store_per_order']:.2f}",
                f"Rs.{row['store_per_order']:.2f}",
                f"Rs.{row['cm_per_order']:.2f}",
                inr_short(row["cm_total"]),
            ])
    story.append(make_table(cn_tbl, [26 * mm, 22 * mm, 22 * mm, 20 * mm, 24 * mm, 21 * mm, 22 * mm, 25 * mm], align_right_cols={1,2,3,4,5,6,7}))
    story.append(Spacer(1, 5))

    story.append(Paragraph("Night Economics by Experiment Group (Why Free Delivery Hurts Breakeven)", s_h2))
    grp_tbl = [["Experiment Group", "Night Orders", "AOV", "Avg Fee", "CM Pre-Store", "BE Ord/Store-Nt", "Refund GMV %"]]
    for row in ar["unit_economics"]["night_by_experiment_group"]:
        grp_tbl.append([
            row["experiment_group"],
            f"{row['orders']:,}",
            f"Rs.{row['aov_gmv']:.2f}",
            f"Rs.{row['avg_fee']:.2f}",
            f"Rs.{row['avg_cm_before_store']:.2f}",
            f"{row['breakeven_orders_per_store_night']:.1f}",
            f"{row['refund_gmv_pct']:.2f}%",
        ])
    story.append(make_table(grp_tbl, [34 * mm, 24 * mm, 22 * mm, 22 * mm, 26 * mm, 28 * mm, 26 * mm], align_right_cols={1,2,3,4,5,6}))
    story.append(Spacer(1, 4))
    story.append(Paragraph("<b>Refund Sensitivity:</b> Cost sheet exact formula gives night CM = <b>-Rs. 21.52/order</b>. Deducting 22% margin on refunded GMV gives <b>-Rs. 24.36/order</b> (day: +Rs. 94.88). Under a worst-case 100% refund write-off, night drops to <b>-Rs. 34.44/order</b>.", s_small))

    # Store-level top/bottom summary table
    story.append(Paragraph("All 16 Night-Enabled Stores (Ordered Worst to Best CM / Night Order)", s_h2))
    st_tbl = [["Store", "City", "Orders", "Ord/Night", "BE Ord/Nt", "% of BE", "CM / Order", "Total CM"]]
    for _, r in store_ue.iterrows():
        st_tbl.append([
            r["store_id"], r["city"], f"{int(r['night_orders']):,}",
            f"{r['orders_per_night']:.1f}", f"{r['breakeven_orders_per_night']:.1f}",
            f"{r['pct_of_breakeven']:.0f}%", f"Rs.{r['cm_per_order']:.2f}", inr_short(r["cm_total"]),
        ])
    story.append(make_table(st_tbl, [20 * mm, 24 * mm, 20 * mm, 22 * mm, 22 * mm, 19 * mm, 26 * mm, 29 * mm], align_right_cols={2,3,4,5,6,7}))

    # ==================================================================
    # PAGE 3: M4 EXPERIMENT READOUT + BONUS HALO & FORECAST
    # ==================================================================
    story.append(PageBreak())
    story.append(Paragraph("SECTION 3 · EXPERIMENT READOUT (M4)", s_kicker))
    story.append(Paragraph("Free Delivery vs Control: Balance, Outcomes &amp; Novelty Decay", s_h1))
    e = ar["experiment"]
    story.append(Paragraph(
        f"<b>Randomisation Check (SRM):</b> {e['srm']['free_delivery_n']:,} free_delivery ({e['srm']['free_delivery_pct']}%) vs "
        f"{e['srm']['control_n']:,} control. χ² = {e['srm']['chi2']}, p = {e['srm']['p_value']:.4f} → <b>PASS</b>. "
        f"<b>Covariate Balance (W1–W8):</b> pre-launch orders/user (p={e['balance']['pre_orders_per_user']['p_value']:.3f}), "
        f"pre-launch GMV/user (p={e['balance']['pre_gmv_per_user']['p_value']:.3f}), tenure (p={e['balance']['tenure_days']['p_value']:.3f}), "
        f"city distribution χ²={e['balance']['city_chi2']} (p={e['balance']['city_p_value']:.3f}) — all cleanly balanced. Compliance = 100%.",
        s_body,
    ))

    exp_rows = [["Metric", "Free Delivery", "Control", "Diff", "95% CI", "Lift %", "p-value"]]
    def add_exp(name, d, pct=False):
        if pct:
            exp_rows.append([name, f"{d['treatment_rate_pct']:.2f}%", f"{d['control_rate_pct']:.2f}%", f"{d['diff_pp']:+.2f} pp", f"[{d['ci_low_pp']:.2f}, {d['ci_high_pp']:.2f}]", f"{d['rel_lift_pct']:+.2f}%", f"{d['p_value']:.2e}" if d["p_value"] < 0.001 else f"{d['p_value']:.4f}"])
        else:
            exp_rows.append([name, f"{d['treatment_mean']:.4f}" if abs(d['treatment_mean'])<10 else f"Rs.{d['treatment_mean']:.2f}", f"{d['control_mean']:.4f}" if abs(d['control_mean'])<10 else f"Rs.{d['control_mean']:.2f}", f"{d['diff']:+.4f}" if abs(d['diff'])<10 else f"{d['diff']:+.2f}", f"[{d['ci_low']:.3f}, {d['ci_high']:.3f}]", f"{d['rel_lift_pct']:+.2f}%", f"{d['p_value']:.2e}" if d["p_value"] < 0.001 else f"{d['p_value']:.4f}"])
    add_exp("Night orders / assigned user", e["night_orders_per_user"])
    add_exp("Night conversion % (>=1 order)", e["night_conversion"], pct=True)
    add_exp("Night repeat % (among converters)", e["night_repeat_rate_among_converters"], pct=True)
    add_exp("Night frequency (orders / converter)", e["night_freq_among_converters"])
    add_exp("Night AOV (GMV)", e["night_aov_gmv"])
    add_exp("Night CM pre-store / order", e["night_cm_before_store_per_order"])
    add_exp("Night CM pre-store / user", e["night_cm_before_store_per_user"])
    add_exp("Night refund order rate", e["night_refund_order_rate"], pct=True)
    add_exp("Day orders / user (post-launch)", e["day_orders_per_user_post"])
    add_exp("Total CM pre-store / user (post)", e["total_cm_before_store_per_user_post"])
    story.append(make_table(exp_rows, [48 * mm, 22 * mm, 22 * mm, 20 * mm, 30 * mm, 19 * mm, 21 * mm], align_right_cols={1,2,3,4,5,6}))
    story.append(Spacer(1, 3))
    story.append(Paragraph(f"<i>Mann-Whitney U robustness check on skewed night orders/user confirms pooled difference (p = {e['night_orders_mann_whitney_p']:.2e}). Incremental CM pre-store: {inr(e['incremental_cm_before_store_inr'])} / {e['incremental_orders_vs_scaled_control']:,.1f} inc orders = <b>{inr(e['incremental_cm_per_incremental_order_inr'])} per incremental order</b>.</i>", s_small))

    story.append(Paragraph("Weekly Novelty Decay (Weeks 9–16 Post-Launch)", s_h2))
    nov_rows = [["Week", "Free Del Orders/User", "Control Orders/User", "Lift %", "95% CI (%)", "p-value", "Interpretation"]]
    for _, r in weekly_nov.iterrows():
        interp = "Strong promo spike" if r["week_num"] <= 10 else ("Decaying lift" if r["p_value"] < 0.05 else ("Borderline (n.s.)" if r["week_num"] == 15 else "Zero lift (gone)"))
        nov_rows.append([r["week_label"], f"{r['treat_opu']:.4f}", f"{r['ctrl_opu']:.4f}", f"{r['lift_pct']:+.2f}%", f"[{r['ci_low_pct']:+.1f}, {r['ci_high_pct']:+.1f}]", f"{r['p_value']:.2e}" if r["p_value"] < 0.001 else f"{r['p_value']:.4f}", interp])
    story.append(make_table(nov_rows, [15 * mm, 29 * mm, 29 * mm, 18 * mm, 30 * mm, 22 * mm, 39 * mm], align_right_cols={1,2,3,4,5}))
    story.append(Paragraph(f"<b>Linear Trend Test:</b> Slope = <b>{e['novelty_trend']['slope_pp_per_week']} pp/week</b>, R² = <b>{e['novelty_trend']['r_squared']:.3f}</b>, p = <b>{e['novelty_trend']['p_value']:.4f}</b>. Pooled 8-week average (+14.85%) masks a complete fade from +36.6% (W9) to -0.03% (W16).", s_small))

    story.append(Paragraph("Heterogeneous Treatment Effects by City (Pooled W9–W16)", s_h2))
    hte_rows = [["City", "Free Del OPU", "Control OPU", "Lift %", "95% CI (%)", "p-value", "CM Diff / User"]]
    for r in ar["hte_city"]:
        hte_rows.append([r["city"], f"{r['treat_opu']:.4f}", f"{r['ctrl_opu']:.4f}", f"{r['lift_pct']:+.2f}%", f"[{r['ci_low_pct']:+.1f}, {r['ci_high_pct']:+.1f}]", f"{r['p_value']:.4f}", inr(r["cm_diff_per_user"])])
    story.append(make_table(hte_rows, [28 * mm, 26 * mm, 26 * mm, 20 * mm, 32 * mm, 22 * mm, 28 * mm], align_right_cols={1,2,3,4,5,6}))

    story.append(Spacer(1, 5))
    story.append(Paragraph("SECTION 4 · BONUS ANALYSES: HALO EFFECT &amp; 4-WEEK DEMAND FORECAST", s_kicker))
    story.append(Paragraph("Bonus 1: Do Night Users Order More During the Day? (No Halo Found)", s_h2))
    h = ar["halo_analysis"]
    halo_rows = [
        ["Method", "Comparison", "Diff (Day Orders/User)", "95% CI", "p-value"],
        ["Naive Post-Launch", "Night vs Non-Night users", f"{h['naive_comparison']['post_day_diff']['diff']:+.4f}", f"[{h['naive_comparison']['post_day_diff']['ci_low']:.3f}, {h['naive_comparison']['post_day_diff']['ci_high']:.3f}]", f"{h['naive_comparison']['post_day_diff']['p_value']:.4f}"],
        ["Pre-Launch Selection Check", "Night vs Non-Night users (W1–8)", f"{h['pre_launch_selection_check']['pre_day_diff']['diff']:+.4f}", f"[{h['pre_launch_selection_check']['pre_day_diff']['ci_low']:.3f}, {h['pre_launch_selection_check']['pre_day_diff']['ci_high']:.3f}]", f"{h['pre_launch_selection_check']['pre_day_diff']['p_value']:.4f}"],
        ["Within-User DiD", "Delta(Post-Pre) Night vs Non-Night", f"{h['did_within_user_change']['did_result']['diff']:+.4f}", f"[{h['did_within_user_change']['did_result']['ci_low']:.3f}, {h['did_within_user_change']['did_result']['ci_high']:.3f}]", f"{h['did_within_user_change']['did_result']['p_value']:.4f}"],
        ["Experimental ITT", "Free Delivery vs Control", f"{h['experimental_itt_day_orders']['diff']:+.4f}", f"[{h['experimental_itt_day_orders']['ci_low']:.3f}, {h['experimental_itt_day_orders']['ci_high']:.3f}]", f"{h['experimental_itt_day_orders']['p_value']:.4f}"],
    ]
    story.append(make_table(halo_rows, [40 * mm, 46 * mm, 33 * mm, 37 * mm, 26 * mm], align_right_cols={2,3,4}))

    story.append(Paragraph("Bonus 2: 4-Week Night Demand Forecast (Weeks 17–20: 23 Nov – 20 Dec 2026)", s_h2))
    fc = ar["forecast"]
    story.append(Paragraph(f"<b>Model:</b> {fc['model']}. <b>Out-of-sample backtest (W15–16 held out):</b> MAPE = <b>{fc['backtest_mape_pct']:.2f}%</b>, RMSE = <b>{fc['backtest_rmse_orders']} orders/day</b>. <b>4-Week Total Forecast:</b> <b>{fc['forecast_4wk_total_orders']:,} orders</b> ({fc['forecast_avg_daily_orders']}/day; linear slope {fc['trend_orders_per_day']:+.2f}/day).", s_body))
    fc_rows = [["City", "Hist Avg/Day", "Forecast Avg/Day", "4-Wk Total Orders", "95% PI (Approx)", "Ord/Store-Night"]]
    for r in fc["by_city"]:
        fc_rows.append([r["city"], f"{r['hist_avg_daily']:.1f}", f"{r['forecast_avg_daily']:.1f}", f"{r['forecast_4wk_total']:,}", f"[{r['ci_low_4wk_approx']:,}, {r['ci_high_4wk_approx']:,}]", f"{r['forecast_orders_per_store_night']:.1f}"])
    story.append(make_table(fc_rows, [30 * mm, 26 * mm, 30 * mm, 30 * mm, 36 * mm, 30 * mm], align_right_cols={1,2,3,4,5}))
    story.append(Paragraph("<i>Note: Forecast reflects status-quo trend; reverting all users to Rs. 25 fee reduces projected volume ~6.9% to control baseline (BLR &amp; MUM remain near/above breakeven).</i>", s_small))

    # ==================================================================
    # PAGE 4: M3 THE 12 BUSINESS QUESTIONS ANSWER TABLE + SQL
    # ==================================================================
    story.append(PageBreak())
    story.append(Paragraph("SECTION 5 · THE 12 BUSINESS QUESTIONS &amp; EXACT SQL (M3)", s_kicker))
    story.append(Paragraph("Verified Answer Table (Executed Directly on data/zippto.db)", s_h1))

    ans_summary = [
        ["#", "Business Question", "Exact Answer"],
        ["Q1", "Delivered orders after cleaning (all 16 weeks)", "316,981 orders"],
        ["Q2", "Net GMV (GMV - refunds) by city since launch, ranked", "#1 Bengaluru Rs. 3.21 Cr (32,123,771.74); #2 Mumbai Rs. 2.92 Cr (29,164,027.49); #3 Gurugram Rs. 1.70 Cr (17,017,372.66); #4 Hyderabad Rs. 1.68 Cr (16,815,852.52)"],
        ["Q3", "Share of orders since launch that are night (%)", "16.89% (29,343 night / 173,726 total)"],
        ["Q4", "Average order value (GMV) night vs day since launch", "Night: Rs. 475.08  |  Day: Rs. 575.30"],
        ["Q5", "On-time % (delivered <= promised) night vs day", "Night: 80.31% (15m SLA, 12.51m avg)  |  Day: 66.58% (10m SLA, 9.12m avg)"],
        ["Q6", "CM per order night vs day (incl. empty store-nights)", "Night: -Rs. 21.52 (-Rs. 6.32 L total)  |  Day: +Rs. 97.17 (+Rs. 1.40 Cr total)"],
        ["Q7", "City with most negative CM per night order", "Hyderabad (-Rs. 52.14 / order; Gurugram close 2nd at -Rs. 50.65)"],
        ["Q8", "Night repeat rate (>=2 night orders among night users)", "85.72% (7,687 / 8,968 unique night customers)"],
        ["Q9", "Refund rate (refunded GMV % of GMV) night vs day", "Night: 2.72% (4.62% of orders)  |  Day: 1.81% (2.99% of orders)"],
        ["Q10", "Duplicate order rows removed", "3,702 rows (1,133 exact + 2,569 cross-system normalized duplicates)"],
        ["Q11", "Raw rows stamped in UTC", "102,224 rows (all source_system = 'legacy_pos', ending in 'Z')"],
        ["Q12", "Experiment: night orders/assigned user & % lift", "free_delivery: 0.7467 (15,754/21,098) vs control: 0.6501 (13,589/20,902) -> +14.85% lift"],
    ]
    story.append(make_table(ans_summary, [10 * mm, 76 * mm, 96 * mm]))
    story.append(Spacer(1, 5))

    story.append(Paragraph("SQL Queries (Reproducible in sql/02_12_questions.sql)", s_h2))
    for i in range(1, 13):
        key = f"Q{i}"
        item = q12.get(key)
        if not item:
            continue
        story.append(Paragraph(f"<b>{item['title']}</b>", s_cell_b))
        story.append(Preformatted(item["sql"], s_code))
        story.append(Spacer(1, 2.5))

    # ==================================================================
    # FINAL SECTION: M7 AI JUDGMENT
    # ==================================================================
    story.append(Spacer(1, 6))
    story.append(Paragraph("SECTION 6 · AI JUDGMENT &amp; VERIFICATION LOG (M7)", s_kicker))
    story.append(Paragraph("Where AI Helped, How We Checked It, &amp; Where It Was Wrong", s_h1))
    ai_rows = [
        [Paragraph("<b>Dimension</b>", s_cell_b), Paragraph("<b>Specific Example</b>", s_cell_b)],
        [Paragraph("<b>Where AI Helped</b>", s_cell), Paragraph("Rapidly profiled 340,249 raw rows across 7 files, drafted vectorized Python cleaning and SQL CTEs for store-night cost allocation, implemented Welch t-tests/z-tests/SRM/OLS seasonal forecasting, and scaffolded the interactive Streamlit dashboard and PDF generator.", s_cell)],
        [Paragraph("<b>How We Verified</b>", s_cell), Paragraph("Cross-checked every Python metric against pure executable SQL in sql/02_12_questions.sql on data/zippto.db; wrote hard assertions (0 unmapped cities, 0 unmatched refunds, 0 FK orphans, 100% experiment compliance); validated exact row reconciliation (340,249 -> 316,981); ran Mann-Whitney U robustness checks and a 14-day forecast backtest (MAPE 4.61%).", s_cell)],
        [Paragraph("<b>Mistake #1 Caught (Naive Dedup)</b>", s_cell), Paragraph("A standard df.drop_duplicates() template only caught 1,133 exact duplicates — missing 2,569 duplicate order_id rows whose city spelling and UTC/IST format differed between app and legacy_pos. Inspecting order_id duplicates after normalisation revealed 0 real field diffs across all 3,702 pairs.", s_cell)],
        [Paragraph("<b>Mistake #2 Caught (Funnel Gap)</b>", s_cell), Paragraph("An early version of the data quality logger counted cancelled orders (8,691) before removing QA test rows, creating a 30-row mismatch against clean_delivered_orders (316,981). Automated reconciliation caught the 30 cancelled test rows; fixed to 8,661 non-test cancelled rows.", s_cell)],
        [Paragraph("<b>Mistake #3 Caught (Refund Bucketing)</b>", s_cell), Paragraph("Using the refund row's created_at timestamp instead of its parent base_order_id shifted refunds by exactly +6 hours, leaking night-order refunds into hours 04:00–05:00 (misclassified as day orders!). Enforcing parent order_id linkage fixed Q2, Q6, and Q9.", s_cell)],
    ]
    story.append(make_table(ai_rows, [40 * mm, 142 * mm]))
    story.append(Spacer(1, 5))
    story.append(Paragraph("Bonus 3: The public Streamlit dashboard includes a zero-API-key <b>'Ask the Data'</b> interactive chat tab that answers live questions over the cleaned dataset with tables and Plotly charts (no login required).", s_small))

    doc.build(story)
    print(f"PDF generated: {pdf_path} ({pdf_path.stat().st_size:,} bytes)")


def build_markdown_docs(dq, q12, ar, store_ue, weekly_nov):
    e = ar["experiment"]
    h = ar["halo_analysis"]
    fc = ar["forecast"]

    cfo_md = f"""# Zippto Night Owl — 1-Page CFO Memo (M6)

**To:** CFO & Growth Lead | **From:** SAI (Data Analyst, Build Track) | **Date:** 23 December 2026
**Scope:** 28 Sep – 22 Nov 2026 (Weeks 9–16, IST) · **316,981** clean delivered orders (16 weeks total)

> **Decision: Keep Night Owl alive, end Free Delivery immediately, and pause Gurugram & Hyderabad night ops (or pilot consolidating 4 → 2 stores each).**
> Restoring the ₹25 night fee everywhere and focusing on Bengaluru & Mumbai swings Night Owl from **−₹6.32 L loss (−₹21.52/order)** to **+₹69.3 K profit (+₹3.90/order) per 8 weeks** — a **+₹7.01 L turnaround (~+₹45.6 L annualised)**.

## 3 Pieces of Evidence

1. **Night orders are variable-positive — fixed store-night costs in two low-density cities create the loss.**
   Every night order earns **+₹48.71** before fixed store cost (`+₹61.99` in control at ₹25 fee; `+₹37.26` in free delivery). Fixed store-night costs of **₹20.61 L** (`₹2,300 × 16 stores × 56 nights = ₹70.23/order`) drive net CM to **−₹21.52/order** (vs `+₹97.17` daytime). **Hyderabad (−₹52.14/order, 22.6 orders/store-night)** and **Gurugram (−₹50.65/order, 23.4)** generate **83.8% (`₹5.29 L / ₹6.32 L`)** of total losses, while **Bengaluru (−₹1.77/order, 45.0)** and **Mumbai (−₹9.41/order, 40.1)** already sit at/above the **37.1 orders/store-night** control breakeven.

2. **Free Delivery's pooled `+14.85%` lift completely decayed to zero by Week 16 while destroying margin.**
   Randomisation passed cleanly (SRM `p = 0.3389`, all pre-launch covariates balanced, 100% compliance). Yet weekly lift decayed from **`+36.6%` (W9)** → `+27.2%` (W10) → `+12.0%` (W11) → `+14.4%` (W12) → `+10.2%` (W13) → `+12.5%` (W14) → `+7.5%` (W15, `p = 0.062`) → **`−0.03%` (W16, `p = 0.994`)** — slope **−4.26 pp/week (`R² = 0.815, p = 0.0022`)**. AOV was flat (`+₹0.99, p = 0.71`) and conversion was flat (`+0.35 pp, p = 0.38`), while sacrificing ₹25/order destroyed **−₹129.20 CM per incremental order** (`−₹2.63 L` total pre-store cost).

3. **No daytime "habit / halo" effect justifies subsidising nights.**
   Naive post-launch day orders are virtually identical (`3.439` vs `3.437, p = 0.96`). Within-user DiD change is slightly negative (`−0.053` orders, `p = 0.089`), and the randomised experiment ITT on day orders is statistically zero (`+0.033` orders/user, `p = 0.275`).

## 8-Week Strategic Scenarios

| Scenario | 8-Wk Orders | Fixed Store Cost | 8-Wk Total CM | CM / Order |
|---|---:|---:|---:|---:|
""" + "\n".join(
        f"| {s['scenario']} | {s['orders_8wk']:,} | ₹{s['store_cost_8wk']:,.0f} | ₹{s['cm_8wk_inr']:,.0f} | ₹{s['cm_per_order_inr']:,.2f} |"
        for s in ar["unit_economics"]["scenarios"]
    ) + """

## Key Risks & Mitigations
- **Churn risk:** Repeat rate is 88.1% (free delivery) vs 83.3% (control). Sunset with 7-day notice and test a minimum-basket waiver (e.g. ₹499+) rather than blanket free delivery.
- **SLA illusion & radius stretch:** Night on-time % (80.31%) beats day (66.58%) only because night promises **15 min** (actual 12.51m) vs day's **10 min** (actual 9.12m). Track actual delivery minutes during any GUR/HYD store consolidation.
- **Refund leakage:** Night refund GMV rate is 1.50× day (2.72% vs 1.81%). Under 22% refund margin loss, CM drops −₹2.84/ord; under 100% write-off, −₹34.44/ord. Audit root causes immediately.
- **Trend cool-down:** Forecast (MAPE 4.61%) shows −1.05 orders/day slope. BLR (39.7/store-night) and MUM (37.9) stay near control breakeven (37.1); pilot a ₹35 night fee (+₹1.83 L/8 wk upside at −5% volume).
"""
    (REPORTS / "cfo_memo.md").write_text(cfo_md, encoding="utf-8")

    # Full markdown report
    q_blocks = []
    for i in range(1, 13):
        key = f"Q{i}"
        item = q12[key]
        res_df = pd.DataFrame(item["result"])
        q_blocks.append(f"### {item['title']}\n\n```text\n{res_df.to_string(index=False)}\n```\n\n```sql\n{item['sql']}\n```\n")

    full_md = cfo_md + "\n\n---\n\n# Technical Report Appendix\n\n## M1: Data Quality Audit\n\n"
    full_md += f"""| Stage / Issue | Rows Affected | Fix |
|---|---:|---|
| Raw `orders.csv` | {dq['raw_rows']:,} | Preserved raw IDs & timestamps |
| Duplicate `order_id` rows | {dq['duplicate_order_id_rows_removed']:,} ({dq['exact_duplicate_rows']:,} exact + {dq['non_exact_cross_system_dups']:,} cross-system) | Normalized city + UTC→IST, deduplicated on `order_id` |
| UTC vs IST timestamps | {dq['utc_raw_rows']:,} `legacy_pos` rows ending in `'Z'` | Converted UTC→IST (+05:30); avoided **17,710** night/day flips (7,504 false night, 10,206 missed) |
| City spelling variants | {dq['non_canonical_city_raw_rows']:,} rows (13 variants → 4 cities) | Mapped case-insensitively with whitespace trimmed |
| QA test orders | {dq['raw_test_rows']:,} raw ({dq['dedup_test_rows_removed']:,} unique, `C_TEST_QA`, GMV=₹1) | Removed all `is_test = True` (cleared all 171 `discount > gmv` rows) |
| Refunds (`-R` rows) | {dq['dedup_refund_rows_linked']:,} negative rows (stamped +6h) | Linked 100% to parent `order_id` (0 unmatched) |
| Cancelled orders | {dq['cancelled_rows_excluded']:,} non-test cancelled rows | Excluded from delivered KPIs |
| Final clean delivered | **{dq['clean_delivered_orders']:,}** | {dq['clean_delivered_pre_launch']:,} pre-launch + {dq['clean_delivered_post_launch']:,} post-launch ({dq['clean_delivered_post_night']:,} night, {dq['clean_delivered_post_day']:,} day) |

## M2: Unit Economics Summary
- **Store-night grid:** 16 night-enabled stores × 56 nights = **896 store-nights** (0 empty), total fixed cost = **₹20,60,800**.
- **Night P&L / order:** Net Rev ₹113.71 − Rider ₹58.00 − Packaging ₹7.00 = **+₹48.71 pre-store CM** − ₹70.23 store cost = **−₹21.52/order**.
- **Day P&L / order:** Net Rev ₹138.99 − Rider ₹34.81 − Packaging ₹7.00 = **+₹97.17/order**.
- **City breakdown (night):** Hyderabad −₹52.14, Gurugram −₹50.65, Mumbai −₹9.41, Bengaluru −₹1.77.

## M3: The 12 Business Questions & SQL Queries

""" + "\n".join(q_blocks) + f"""
## M4: Experiment Readout Highlights
- **SRM:** {e['srm']['free_delivery_n']:,} vs {e['srm']['control_n']:,} (`χ² = {e['srm']['chi2']}`, `p = {e['srm']['p_value']:.4f}`) — PASS.
- **Pooled Night Orders/User:** `0.7467` vs `0.6501` (`+{e['night_orders_per_user']['rel_lift_pct']:.2f}%`, `p = {e['night_orders_per_user']['p_value']:.2e}`).
- **Novelty decay slope:** `{e['novelty_trend']['slope_pp_per_week']} pp/week` (`R² = {e['novelty_trend']['r_squared']:.3f}`, `p = {e['novelty_trend']['p_value']:.4f}`) — **Week 16 lift = −0.03% (`p = 0.994`)**.
- **Incremental CM before store cost:** ₹{e['incremental_cm_before_store_inr']:,.2f} across {e['incremental_orders_vs_scaled_control']:,.1f} incremental orders = **₹{e['incremental_cm_per_incremental_order_inr']:,.2f} per incremental order**.

## Bonus Analyses
1. **Daytime Halo:** Naive diff `{h['naive_comparison']['post_day_diff']['diff']:+.4f}` (`p={h['naive_comparison']['post_day_diff']['p_value']:.3f}`), DiD `{h['did_within_user_change']['did_result']['diff']:+.4f}` (`p={h['did_within_user_change']['did_result']['p_value']:.3f}`), ITT `{h['experimental_itt_day_orders']['diff']:+.4f}` (`p={h['experimental_itt_day_orders']['p_value']:.3f}`) — no halo effect.
2. **4-Week Demand Forecast (W17–W20):** **{fc['forecast_4wk_total_orders']:,} orders** ({fc['forecast_avg_daily_orders']}/day), backtest MAPE **{fc['backtest_mape_pct']:.2f}%**.
3. **Ask the Data Chat:** Live, zero-API-key interactive chat tab inside `app/app.py`.

## M7: AI Judgment
1. **Where AI helped:** Fast profiling of 340,249 rows, vectorized cleaning pipeline, SQL CTE generation, statistical testing (Welch t, z-test, SRM, Mann-Whitney U, OLS forecast), Streamlit UI, and PDF generation.
2. **How we verified:** Re-ran all 12 questions in pure SQL against `data/zippto.db`; enforced hard assertions on unmapped cities, unmatched refunds, FK orphans, and exact funnel reconciliation.
3. **Where AI was wrong:**
   - Naive `df.drop_duplicates()` found only **1,133** exact duplicates, missing **2,569** cross-system (`app` vs `legacy_pos`) duplicate `order_id`s (true count: **3,702**).
   - First audit log counted cancelled orders before removing test rows (`8,691` vs true `8,661`, a 30-row funnel mismatch).
   - Refund rows are stamped exactly `+6 hours` after parent orders — bucketing by refund timestamp shifts night refunds into hours 04:00–05:00! Fixed via parent `order_id` join.
"""
    (REPORTS / "zippto_night_owl_report.md").write_text(full_md, encoding="utf-8")

    # Submission copy (<= 600 chars!)
    three_lines = (
        "Built an end-to-end Zippto Night Owl analysis (SQLite, pure SQL, Python, Streamlit, PDF report) cleaning 340,249 raw rows to 316,981 delivered orders—fixing 3,702 cross-system duplicates, 102,224 UTC timestamps, 13 city variants, 900 test orders, and 10,005 refunds. "
        "Found Night Owl loses Rs 6.32L (-Rs 21.52/order): HYD/GUR drive 83.8% of losses while free delivery's +14.85% lift faded to -0.03% by W16 with zero daytime halo. "
        "Recommends ending free delivery & keeping BLR+MUM (+Rs 69.3K/8 wk), plus What-If simulator, 4-wk forecast (4.61% MAPE), and Ask-the-Data chat."
    )
    assert len(three_lines) <= 600, f"Too long: {len(three_lines)}"
    sub_md = f"""# India AI Open Round 2 — Submission Copy & Deployment Checklist

## "What you built, in 3 lines" ({len(three_lines)}/600 characters)

```text
{three_lines}
```

## Quick Deployment Steps (Takes ~5 minutes)

1. **Create a NEW public GitHub repo** (e.g., `zippto-night-owl`) created after 21 Dec 2026, 12 AM IST.
2. Push this folder (note: `data/zippto.db` is ignored via `.gitignore` since it is large; `data/processed/*.parquet` + JSON/CSV files are lightweight and commit cleanly so Streamlit Community Cloud runs instantly!):
   ```bash
   cd "c:\\Users\\hp\\Downloads\\zippto-night-owl"
   git init
   git add .
   git commit -m "Zippto Night Owl: cleaning pipeline, SQL, analytics, Streamlit dashboard, CFO memo & report"
   git branch -M main
   git remote add origin https://github.com/<YOUR_USERNAME>/zippto-night-owl.git
   git push -u origin main
   ```
   *(Tip: Check commits spread cleanly — the evaluation checklist mentions commits across the build period.)*
3. **Deploy live Streamlit Dashboard (free, public, no login required):**
   - Visit https://share.streamlit.io → Sign in with GitHub → **New app**
   - Repo: `<YOUR_USERNAME>/zippto-night-owl` | Branch: `main` | Main file path: `app/app.py`
   - Click **Deploy** → Verify the public URL opens cleanly in an **incognito window** with all filters & tabs working!
4. **Report Link (public, no login):**
   - Use the raw/viewer link to `reports/zippto_night_owl_report.pdf` in your public GitHub repo (OR upload it to Google Drive set to *"Anyone with the link can view"*).
5. **Pre-submit check:**
   - [ ] Repo is public, created after 21 Dec 12 AM IST
   - [ ] Live dashboard opens in incognito without login, filters & Ask-the-Data chat work
   - [ ] Report opens without login and includes 1-page CFO memo + all 12 Qs + SQL
   - [ ] Queries in `sql/02_12_questions.sql` match the report numbers verbatim
"""
    (REPORTS / "submission_copy.md").write_text(sub_md, encoding="utf-8")
    print(f"Markdown docs & submission copy written ({len(three_lines)} chars for 3-line summary).")


def main():
    with open(PROC / "data_quality_log.json") as f:
        dq = json.load(f)
    with open(PROC / "q12_answers.json") as f:
        q12 = json.load(f)
    with open(PROC / "analysis_results.json") as f:
        ar = json.load(f)
    store_ue = pd.read_csv(PROC / "ue_store_night.csv")
    weekly_nov = pd.read_csv(PROC / "exp_weekly_novelty.csv")

    build_pdf(dq, q12, ar, store_ue, weekly_nov)
    build_markdown_docs(dq, q12, ar, store_ue, weekly_nov)


if __name__ == "__main__":
    main()
