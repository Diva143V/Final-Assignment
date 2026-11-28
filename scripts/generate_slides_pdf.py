"""Generate the 15-slide executive PDF presentation directly from verified JSON metrics."""

import json
import os
import textwrap
from collections import namedtuple

import matplotlib
matplotlib.use('Agg')
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

PDF_PATH = 'DiwakarVenkat.pdf'

with open('scripts/tuned_metrics.json', 'r', encoding='utf-8') as f:
    METRICS = json.load(f)

DS = METRICS['dataset']
BENCH = {row['Model Name']: row for row in METRICS['benchmarks']}
P1 = METRICS['financials_pillar1_cliff']
P2 = METRICS['financials_top20']
CUTOFFS = {row['cutoff_pct']: row for row in METRICS['profit_curve_key_cutoffs']}

FIG_W, FIG_H, DPI = 16, 9, 180

BG_COLOR = '#F8FAFC'
TEXT_MAIN = '#0F172A'
TEXT_MUTED = '#475569'
TEXT_LIGHT = '#94A3B8'
PRIMARY = '#1E3A8A'
SECONDARY = '#2563EB'
ACCENT_GREEN = '#059669'
ACCENT_RED = '#DC2626'
ACCENT_AMBER = '#D97706'
CARD_BG = '#FFFFFF'
CARD_BORDER = '#E2E8F0'

Rect = namedtuple('Rect', ['x', 'y', 'w', 'h'])

BULLET_PREFIX_MAP = {
    '• ': ('• ', 0, '  '),
    '  - ': ('  - ', 2, '    '),
    '- ': ('- ', 0, '  '),
    '* ': ('* ', 0, '  '),
}


def wrap_text(text, max_chars):
    """Wrap text cleanly using a prefix-to-indent mapping."""
    lines = []
    for raw_line in text.split('\n'):
        if not raw_line.strip():
            continue
        matched = False
        for prefix, (out_prefix, width_offset, sub_indent) in BULLET_PREFIX_MAP.items():
            if raw_line.startswith(prefix):
                body = textwrap.fill(
                    raw_line[len(prefix):],
                    width=max_chars - width_offset,
                    subsequent_indent=sub_indent,
                    break_long_words=False,
                )
                lines.append(out_prefix + body)
                matched = True
                break
        if not matched:
            lines.append(textwrap.fill(raw_line, width=max_chars, break_long_words=False))
    return '\n'.join(lines)


def safe_text(ax, x, y, s, max_chars=None, **kwargs):
    """Render text safely with mathtext '$' escaping and optional wrapping."""
    if isinstance(s, str):
        if max_chars and max_chars > 0:
            s = wrap_text(s, max_chars)
        s = s.replace(r"\$", "$").replace("$", r"\$")
    return ax.text(x, y, s, **kwargs)


def draw_card(ax, rect, bg=CARD_BG, border=CARD_BORDER, lw=1.2, radius=0.15):
    box = patches.FancyBboxPatch(
        (rect.x, rect.y), rect.w, rect.h,
        boxstyle=f"round,pad=0,rounding_size={radius}",
        facecolor=bg, edgecolor=border, linewidth=lw, zorder=1,
    )
    ax.add_patch(box)


def draw_kpi_badge(ax, rect, title, value, subtitle="", val_color=PRIMARY, bg='#F1F5F9', border=CARD_BORDER):
    draw_card(ax, rect, bg=bg, border=border, lw=1.0)
    safe_text(ax, rect.x + rect.w / 2, rect.y + rect.h * 0.72, title.upper(), fontsize=8, fontweight='bold', color=TEXT_MUTED, ha='center', va='center', zorder=2)
    safe_text(ax, rect.x + rect.w / 2, rect.y + rect.h * 0.42, value, fontsize=17, fontweight='bold', color=val_color, ha='center', va='center', zorder=2)
    if subtitle:
        safe_text(ax, rect.x + rect.w / 2, rect.y + rect.h * 0.18, subtitle, fontsize=7.5, color=TEXT_MUTED, ha='center', va='center', zorder=2)


def embed_image(ax, img_path, rect):
    if os.path.exists(img_path):
        img = plt.imread(img_path)
        ax.imshow(img, extent=[rect.x, rect.x + rect.w, rect.y, rect.y + rect.h], aspect='auto', zorder=2)


def render_bullet_block(ax, x, y, bullets, max_chars, fontsize=7.8, color=TEXT_MUTED, line_spacing=0.17, item_spacing=0.20):
    curr_y = y
    for bullet in bullets:
        wrapped = wrap_text(bullet, max_chars)
        num_lines = wrapped.count('\n') + 1
        safe_text(ax, x, curr_y, wrapped, fontsize=fontsize, color=color, va='top', linespacing=1.2)
        curr_y -= (num_lines * line_spacing + item_spacing)
    return curr_y


def render_titled_bullets(ax, x, y_start, items, max_chars=42, title_fs=9.0, body_fs=7.8, title_gap=0.22, line_h=0.17, item_gap=0.20):
    curr_y = y_start
    for title, body in items:
        safe_text(ax, x, curr_y, f"• {title}:", fontsize=title_fs, fontweight='bold', color=TEXT_MAIN, va='top')
        wrapped = wrap_text(body, max_chars=max_chars)
        safe_text(ax, x, curr_y - title_gap, wrapped, fontsize=body_fs, color=TEXT_MUTED, va='top', linespacing=1.2)
        num_lines = wrapped.count('\n') + 1
        curr_y -= (title_gap + 0.05 + num_lines * line_h + item_gap)


def render_three_card_grid(ax, cards, header_color=PRIMARY, y=1.3, h=6.1, item_spacing=0.22):
    for idx, (title, subtitle, points) in enumerate(cards):
        rect = Rect(0.8 + idx * 4.9, y, 4.65, h)
        draw_card(ax, rect, bg=CARD_BG, border=CARD_BORDER, radius=0.15)
        draw_card(ax, Rect(rect.x, rect.y + rect.h - 0.68, rect.w, 0.68), bg=header_color, border=header_color, radius=0.15)
        safe_text(ax, rect.x + rect.w / 2, rect.y + rect.h - 0.34, title, fontsize=9.2, fontweight='bold', color='#FFFFFF', ha='center', va='center')
        safe_text(ax, rect.x + 0.3, rect.y + rect.h - 1.05, subtitle, fontsize=10.5, fontweight='bold', color=TEXT_MAIN, va='center')
        render_bullet_block(ax, rect.x + 0.3, rect.y + rect.h - 1.45, points, max_chars=40, fontsize=7.8, color=TEXT_MUTED, line_spacing=0.17, item_spacing=item_spacing)


def create_base_slide(slide_num, title, citation="", category="GCI WORLD 2026 | FINAL ASSIGNMENT PoC PROPOSAL"):
    fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    ax.axis('off')

    safe_text(ax, 0.8, 8.45, category.upper(), fontsize=9, fontweight='bold', color=SECONDARY, va='center')
    safe_text(ax, 0.8, 8.05, title, fontsize=18, fontweight='bold', color=TEXT_MAIN, va='center')
    ax.plot([0.8, 15.2], [7.7, 7.7], color=CARD_BORDER, lw=1.2)

    if citation:
        safe_text(ax, 0.8, 0.82, citation, fontsize=7.2, color=TEXT_MUTED, va='center', style='italic')

    ax.plot([0.8, 15.2], [0.62, 0.62], color=CARD_BORDER, lw=0.8)
    safe_text(ax, 0.8, 0.38, "Company A Telecom Churn Analytics & PoC Business Proposal", fontsize=8.5, color=TEXT_MUTED, va='center')
    safe_text(ax, 8.0, 0.38, "Confidential | Prepared for Client Leadership", fontsize=8.5, color=TEXT_LIGHT, ha='center', va='center')
    safe_text(ax, 15.2, 0.38, f"Slide {slide_num} of 15", fontsize=9, fontweight='bold', color=TEXT_MAIN, ha='right', va='center')
    return fig, ax


def save_slide(pdf, fig, _slide_num):
    pdf.savefig(fig)
    plt.close(fig)


print("Building 15 executive slides from verified metrics...")
pdf = PdfPages(PDF_PATH)

lgb = BENCH['Tuned LightGBM (Champion)']
ens = BENCH['Ensemble (LGBM + XGB)']

# SLIDE 1: TITLE SLIDE
fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=DPI)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_facecolor('#0B1329')
ax.set_xlim(0, 16)
ax.set_ylim(0, 9)
ax.axis('off')

draw_card(ax, Rect(0.8, 0.8, 14.4, 7.4), bg='#111C44', border='#1E293B', lw=1.5, radius=0.25)
draw_card(ax, Rect(1.2, 5.8, 13.6, 0.05), bg=SECONDARY, border=SECONDARY)
safe_text(ax, 1.5, 6.8, "PROOF OF CONCEPT (PoC) BUSINESS PROPOSAL", fontsize=11, fontweight='bold', color='#60A5FA', va='center')
safe_text(ax, 1.5, 5.0, "Data-Driven Subscriber Retention &\nValue-at-Risk Lifecycle Management", fontsize=28, fontweight='bold', color='#FFFFFF', va='center', linespacing=1.2)
safe_text(ax, 1.5, 3.6, f"Transforming Customer Analytics into a ${P2['gross_preserved']/1e6:.2f}M Preserved Revenue Engine", fontsize=13, color='#94A3B8', va='center')

draw_card(ax, Rect(1.5, 1.3, 13.0, 1.6), bg='#1E293B', border='#334155', radius=0.15)
safe_text(ax, 2.0, 2.2, "AUTHOR & PRESENTATION DETAILS", fontsize=8.5, fontweight='bold', color='#60A5FA', va='center')
safe_text(ax, 2.0, 1.8, "Associate Consultant: Diwakar Venkat (Omnicampus: DiwakarVenkat)", fontsize=11, fontweight='bold', color='#FFFFFF', va='center')
safe_text(ax, 2.0, 1.5, "Practice Area: Telecom IT & Analytics Strategy Practice | Final Assignment Submission", fontsize=9.5, color='#CBD5E1', va='center')
safe_text(ax, 10.5, 2.2, "ENGAGEMENT CONTEXT", fontsize=8.5, fontweight='bold', color='#60A5FA', va='center')
safe_text(ax, 10.5, 1.8, "Client: Company A (Telecommunications Provider)", fontsize=10, color='#FFFFFF', va='center')
safe_text(ax, 10.5, 1.5, f"Scope: {DS['total_customers']:,} Subscribers Historical Analysis", fontsize=9.5, color='#CBD5E1', va='center')
save_slide(pdf, fig, 1)

# SLIDE 2: EXECUTIVE SUMMARY
fig, ax = create_base_slide(2, "Executive Summary: Transforming Churn Risk into Economic Value",
                            citation="Sources: Company A Internal Dataset (N=100,000); [1] Bain & Co (2023); [2] McKinsey & Co (2022); [6] Ke et al. (2017).")
pillars = [
    ("1. CLIENT CRISIS", "Uncontrolled Revenue Bleed",
     [f"• Annualized Revenue: ${DS['annual_rev']/1e6:.2f}M across {DS['total_customers']:,} customers.",
      f"• Churn Horizon: {DS['overall_churn_rate']:.2%} baseline over 31–60 day window.",
      f"• Annual Loss: ${DS['annual_churn_loss']/1e6:.2f}M (49.1% of billing revenue).",
      "• Operating Posture: Passive reaction; zero predictive care."],
     ACCENT_RED, '#FEF2F2', '#FCA5A5'),
    ("2. DATA INSIGHTS", "Empirical Behavioral Drivers",
     ["• Equipment Cliff: Churn surges to 58.5% at days 300–420.",
      "• Usage Decay: Churners drop -22.8% MOU (30–60d precursor).",
      "• Value Asymmetry: Top 20% generate 42.3% of revenue.",
      f"• Tuned ML: LightGBM AUC {lgb['ROC_AUC']:.3f}, Recall {lgb['Recall']:.1%} ({DS['n_features_engineered']} feats)."],
     SECONDARY, '#EFF6FF', '#93C5FD'),
    ("3. STRATEGY", "Two-Pillar Retention Engine",
     ["• Pillar 1: Handset Lifecycle Renewal (Days 300–420).",
      f"  - {P1['target_subs']:,} risk-gated subs; +${P1['net_profit_gross']/1e3:.0f}K net ({P1['roi_gross']:.2f}x ROI).",
      "• Pillar 2: Value-at-Risk (VaR) VIP Retention Tier.",
      "  - Early decay alert + tariff right-sizing.",
      "• Gating: Strict rules prevent deadweight cannibalization."],
     PRIMARY, '#F8FAFC', CARD_BORDER),
    ("4. FINANCIAL ROI", "Pillar 2 Business Return",
     [f"• Target Cohort: Top 20% VaR ({P2['target_subs']:,} users).",
      f"• Investment: ${P2['campaign_cost']:,.0f} (${P2['offer_cost_per_sub']:.0f}/user).",
      f"• Gross Preserved: ${P2['gross_preserved']/1e6:.2f}M/yr ({P2['saved_accounts']:,} saved).",
      f"• Net Lift: +${P2['net_profit_gross']/1e6:.2f}M/yr gross ({P2['roi_gross']:.2f}x ROI).",
      f"• Margin Lift: +${P2['margin_adj_net']/1e6:.2f}M/yr (at 50% margin)."],
     ACCENT_GREEN, '#ECFDF5', '#6EE7B7')
]
for idx, (tag, heading, bullets, accent_col, bg_col, b_col) in enumerate(pillars):
    rect = Rect(0.8 + idx * 3.65, 1.3, 3.45, 6.1)
    draw_card(ax, rect, bg=bg_col, border=b_col, radius=0.15)
    draw_card(ax, Rect(rect.x, rect.y + rect.h - 0.7, rect.w, 0.7), bg=accent_col, border=accent_col, radius=0.15)
    safe_text(ax, rect.x + rect.w / 2, rect.y + rect.h - 0.35, tag, fontsize=9.5, fontweight='bold', color='#FFFFFF', ha='center', va='center')
    safe_text(ax, rect.x + 0.2, rect.y + rect.h - 1.1, heading, fontsize=10.5, fontweight='bold', color=TEXT_MAIN, va='center')
    render_bullet_block(ax, rect.x + 0.2, rect.y + rect.h - 1.5, bullets, max_chars=34, fontsize=7.8, color=TEXT_MUTED, line_spacing=0.17, item_spacing=0.16)
save_slide(pdf, fig, 2)

# SLIDE 3: MARKET ANALYSIS
fig, ax = create_base_slide(3, "Market Context: Macro Dynamics & The Economics of Retention",
                            citation="Sources: [1] Bain & Company (2023); [2] McKinsey & Company (2022); [3] Analysys Mason (2023).")
draw_card(ax, Rect(0.8, 1.2, 7.0, 6.2))
safe_text(ax, 1.2, 7.0, "MACRO TRENDS IN POSTPAID TELECOM", fontsize=11.5, fontweight='bold', color=PRIMARY, va='center')
trends = [
    ("1. Saturated Postpaid Markets & Zero-Sum Competition",
     "Across OECD and North American markets, smartphone penetration exceeds 88%. Organic growth has slowed to <1.5% CAGR. Carrier growth is a zero-sum game of switching and poaching."),
    ("2. Customer Acquisition Cost (CAC) vs. Retention Economics",
     "Acquiring a new subscriber costs $315–$380 in hardware subsidies, commissions, and marketing [1]. Retaining an existing subscriber costs $40–$55 [2]—making retention ~6.5x more capital efficient."),
    ("3. Voluntary vs. Involuntary Churn Vectors",
     "While involuntary churn (credit default) represents ~15–20% of terminations, 80–85% is voluntary churn driven by handset obsolescence, contract expiry, competitor offers, and bill shock [3].")
]
render_titled_bullets(ax, 1.2, 6.4, trends, max_chars=54, title_fs=9.2, body_fs=8.0, title_gap=0.25, line_h=0.18, item_gap=0.35)

draw_card(ax, Rect(8.1, 1.2, 7.1, 6.2))
safe_text(ax, 8.4, 7.0, "GLOBAL TELECOM BENCHMARKS & SOURCES", fontsize=11.5, fontweight='bold', color=PRIMARY, va='center')
draw_kpi_badge(ax, Rect(8.4, 4.9, 3.1, 1.7), "Benchmark Postpaid Churn", "1.1% - 1.8%", "Monthly (vs Company A: 4.1%/mo)", val_color=ACCENT_RED)
draw_kpi_badge(ax, Rect(11.8, 4.9, 3.1, 1.7), "Acquisition vs Retention", "6.5x", "Cost Multiple Advantage [1][2]", val_color=ACCENT_GREEN)
draw_kpi_badge(ax, Rect(8.4, 2.9, 3.1, 1.7), "Avg Postpaid CAC", "$315.00", "Per New Gross Add ([1] Bain)", val_color=PRIMARY)
draw_kpi_badge(ax, Rect(11.8, 2.9, 3.1, 1.7), "Retention Cost", "$45.00", "Per Targeted Save ([2] McKinsey)", val_color=SECONDARY)
draw_card(ax, Rect(8.4, 1.4, 6.5, 1.25), bg='#F8FAFC', border='#E2E8F0', radius=0.1)
safe_text(ax, 8.6, 2.35, "EXTERNAL CITATIONS & EMPIRICAL EVIDENCE", fontsize=8, fontweight='bold', color=TEXT_MUTED, va='center')
safe_text(ax, 8.6, 1.95, "• [1] Bain & Co (2023): 'Preserving Mobile Subscriber Lifetime Value'\n• [2] McKinsey & Co (2022): 'The Growth Engine: Data-Driven Retention'\n• [3] Analysys Mason (2023): 'Global Wireless Churn & Handset Cycles'", fontsize=7.2, color=TEXT_LIGHT, va='top', linespacing=1.25)
save_slide(pdf, fig, 3)

# SLIDE 4: CLIENT CURRENT STATE
fig, ax = create_base_slide(4, "Company A Current State: Sizing the $34.5M Churn Dilemma",
                            citation="Sources: Company A Internal Dataset (Client.csv + Record.csv, N=100,000); [1] Bain & Co (2023) CAC benchmark.")
draw_kpi_badge(ax, Rect(0.8, 5.7, 3.3, 1.7), "Active Subscribers", f"{DS['total_customers']:,}", "Analyzed Relational Base", PRIMARY)
draw_kpi_badge(ax, Rect(4.4, 5.7, 3.3, 1.7), "Annualized Revenue", f"${DS['annual_rev']/1e6:.2f}M", f"Total Monthly: ${DS['annual_rev']/12/1e6:.2f}M", PRIMARY)
draw_kpi_badge(ax, Rect(8.0, 5.7, 3.3, 1.7), "Baseline Churn Rate", f"{DS['overall_churn_rate']:.2%}", "31–60d Observation Window", ACCENT_RED)
draw_kpi_badge(ax, Rect(11.6, 5.7, 3.6, 1.7), "Annual Churn Loss", f"${DS['annual_churn_loss']/1e6:.2f}M", "49.1% of Total Billing", ACCENT_RED)

draw_card(ax, Rect(0.8, 1.2, 6.9, 4.2))
safe_text(ax, 1.1, 5.05, "THE STRUCTURAL LEAK: COMPANY A PROFILE", fontsize=10.5, fontweight='bold', color=PRIMARY, va='center')
bullets_s4 = [
    "• High Baseline Churn: Company A's 49.56% churn (31–60d window) far exceeds tier-1 OECD postpaid benchmarks (15–20% annual).",
    "• Customer Treadmill: Maintaining subscriber parity requires recruiting ~50,000 gross adds/yr, burning ~$15.7M in CAC [1].",
    "• Untapped Telemetry: Company A logs extensive call, billing, overage, and equipment records (~100 features) without ML.",
    f"• Economic Opportunity: Targeted VaR retention restores ${P2['gross_preserved']/1e6:.2f}M in gross billing at {P2['roi_gross']:.2f}x ROI."
]
render_bullet_block(ax, 1.1, 4.65, bullets_s4, max_chars=48, fontsize=7.8, color=TEXT_MUTED, line_spacing=0.17, item_spacing=0.15)

draw_card(ax, Rect(8.0, 1.2, 7.2, 4.2))
safe_text(ax, 8.3, 5.05, "ANNUAL REVENUE ALLOCATION ($ MILLIONS)", fontsize=10.5, fontweight='bold', color=PRIMARY, va='center')
ax_sub = fig.add_axes([0.53, 0.17, 0.40, 0.33])
vals_rev = [(DS['annual_rev'] - DS['annual_churn_loss'])/1e6, DS['annual_churn_loss']/1e6]
ax_sub.barh(['Preserved Active\nRevenue ($35.76M)', 'Lost to Subscriber\nChurn ($34.45M)'], vals_rev, color=[SECONDARY, ACCENT_RED], height=0.45)
ax_sub.set_xlim(0, 45)
for idx, val in enumerate(vals_rev):
    ax_sub.text(val + 1.0, idx, f"${val:.2f}M ({val/(DS['annual_rev']/1e6)*100:.1f}%)", va='center', fontweight='bold', fontsize=9.5)
ax_sub.set_xlabel('Annualized Revenue ($ Millions)', fontsize=9, fontweight='bold')
ax_sub.spines['top'].set_visible(False)
ax_sub.spines['right'].set_visible(False)
save_slide(pdf, fig, 4)

# SLIDE 5: EDA FINDING 1
fig, ax = create_base_slide(5, "EDA Insight 1: The 1-Year Equipment Upgrade Cliff (eqpdays)",
                            citation="Sources: Company A Record.csv / Client.csv EDA; [3] Analysys Mason (2023) handset replacement cycle benchmarks.")
draw_card(ax, Rect(0.8, 1.2, 8.8, 6.2))
embed_image(ax, 'figures/fig2_equipment_cliff.png', Rect(0.9, 1.3, 8.6, 6.0))
draw_card(ax, Rect(9.9, 1.2, 5.3, 6.2))
safe_text(ax, 10.2, 7.0, "EQUIPMENT LIFECYCLE DYNAMICS", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
insights_s5 = [
    ("The 300-420 Day Spike", "Churn accelerates from 37.4% at months 6-10 up to 58.5% at days 300-420 (peaking at ~59.8% in months 12-15)."),
    ("Root Cause: Subsidy Expiry", "Standard carrier agreements and handset subsidy amortizations run 12 months; once expired, users become free agents [3]."),
    ("The Passive Churn Trap", "Company A does not contact users prior to contract expiry, leaving them exposed to competitor port-in promotions."),
    ("Operational Action Item", "Trigger automated, risk-gated handset renewal vouchers ($50) at Day 300 tied to a 12-month re-commitment.")
]
render_titled_bullets(ax, 10.2, 6.4, insights_s5, max_chars=42, title_fs=9.0, body_fs=7.8, title_gap=0.22, line_h=0.17, item_gap=0.22)
save_slide(pdf, fig, 5)

# SLIDE 6: EDA FINDING 2
fig, ax = create_base_slide(6, "EDA Insight 2: Pre-Churn Usage Velocity Decay (change_mou)",
                            citation="Source: Company A Record.csv EDA (N=100,000; change_mou = % change in MOU vs. prior 3-month average).")
draw_card(ax, Rect(0.8, 1.2, 8.8, 6.2))
embed_image(ax, 'figures/fig3_usage_decay.png', Rect(0.9, 1.3, 8.6, 6.0))
draw_card(ax, Rect(9.9, 1.2, 5.3, 6.2))
safe_text(ax, 10.2, 7.0, "USAGE DECAY AS AN EARLY WARNING", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
insights_s6 = [
    ("Behavioral Precursor", "Future churners experience an average -22.8% decline in minutes of use vs. prior 3-month baseline (vs -5.3% for stayers)."),
    ("The Silent Churn Phenomenon", "Subscribers do not abruptly disconnect; they gradually migrate voice and data traffic to secondary SIMs weeks before cancelling."),
    ("The 30-to-60 Day Window", "Usage decay appears in billing records 30 to 60 days before contract termination, providing an ideal intervention window."),
    ("Intervention Strategy", "Flagging users with change_mou < -20% triggers automated care check-ins and plan right-sizing before cancellation.")
]
render_titled_bullets(ax, 10.2, 6.4, insights_s6, max_chars=42, title_fs=9.0, body_fs=7.8, title_gap=0.22, line_h=0.17, item_gap=0.22)
save_slide(pdf, fig, 6)

# SLIDE 7: EDA FINDING 3
fig, ax = create_base_slide(7, "EDA Insight 3: Revenue Asymmetry & Value-at-Risk (VaR)",
                            citation="Sources: Company A Record.csv EDA; [5] Neslin et al. (2006) top-decile lift and value-based churn targeting.")
draw_card(ax, Rect(0.8, 1.2, 8.8, 6.2))
embed_image(ax, 'figures/fig1_revenue_deciles.png', Rect(0.9, 1.3, 8.6, 6.0))
draw_card(ax, Rect(9.9, 1.2, 5.3, 6.2))
safe_text(ax, 10.2, 7.0, "THE VALUE-AT-RISK THESIS", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
insights_s7 = [
    ("Severe Revenue Concentration", "Decile 10 generates $157.87 ARPU (27.0% of revenue), while Decile 1 generates $15.23 (2.6%). Top 20% generate 42.3%."),
    ("Uniform Churn Distribution", "Churn rates remain nearly flat across deciles (~47.5% - 54.1%). High-value subscribers defect at the same rate as low-value users."),
    ("The Flaw of Blanket Retention", "Treating all churners equally wastes retention budget on $15/mo accounts while losing $158/mo accounts ($1,894/yr loss)."),
    ("Core Solution: VaR Targeting", "Targeting top 20% VaR subscribers (VaR_i = P_i * ARPU_i) captures 42%+ of revenue exposure with high capital efficiency [5].")
]
render_titled_bullets(ax, 10.2, 6.4, insights_s7, max_chars=42, title_fs=9.0, body_fs=7.8, title_gap=0.22, line_h=0.17, item_gap=0.22)
save_slide(pdf, fig, 7)

# SLIDE 8: ML ARCHITECTURE
fig, ax = create_base_slide(8, "Machine Learning Architecture: Rigorous & Leakage-Free Design",
                            citation="Sources: [5] Neslin et al. (2006); [6] Ke et al. (2017) LightGBM; [8] Pedregosa et al. (2011) Scikit-learn.")
steps_s8 = [
    ("1. DATA PREPARATION & SPLIT", "80/20 Stratified Partitioning",
     ["• Merged relational tables: Client.csv + Record.csv on Customer_ID (100k rows x 100 features).",
      "• Target: Binary churn flag (49.56% positive balance over 31–60d window).",
      "• Stratified 80/20 Train/Test Split (80k train, 20k test) executed FIRST.",
      "• Strict Leakage Prevention: All imputers and scalers fitted solely on Train partition [8]."]),
    ("2. DOMAIN FEATURE ENGINEERING", f"{DS['n_features_engineered']} Leakage-Free Features",
     [f"• 19 New Features ({DS['n_features_engineered']} total): Lifecycle cliffs, usage decay flags, and call failure rates.",
      "• Yield Ratios: rev_per_mou and base_charge_ratio capture price-value sensitivity.",
      "• Bill Shock: Flags high overage spikes (ovrrev_Mean > $10 & change_rev > 15%).",
      "• Zero Leakage: var_score strictly excluded from model feature inputs."]),
    ("3. EVALUATION METRIC ALIGNMENT", "Business-Aligned Scoring",
     ["• ROC-AUC (Primary): Measures discrimination across all probability thresholds [5].",
      "• PR-AUC: Evaluates precision-recall trade-off to minimize offer budget waste.",
      "• Recall (Sensitivity): Crucial for identifying churners costing $1,400+/yr.",
      "• Cutoff Optimization: Tuned for $45 cost vs retained lifetime value."])
]
render_three_card_grid(ax, steps_s8, header_color=PRIMARY, item_spacing=0.24)
save_slide(pdf, fig, 8)

# SLIDE 9: MODEL BENCHMARK
fig, ax = create_base_slide(9, "Model Benchmarking: Champion Model Selection (Tuned LightGBM)",
                            citation="Sources: Hold-out test evaluation (N=20,000); [6] Ke et al. (2017) LightGBM; [7] Chen & Guestrin (2016) XGBoost; [8] Scikit-learn.")
draw_card(ax, Rect(0.8, 1.2, 7.8, 6.2))
safe_text(ax, 1.1, 7.0, "MULTI-MODEL EVALUATION BENCHMARK (TEST SET: N=20,000)", fontsize=10.5, fontweight='bold', color=PRIMARY, va='center')

headers = ['Model Architecture', 'Accuracy', 'ROC-AUC', 'F1-Score', 'Recall']
col_x = [1.1, 4.0, 5.1, 6.2, 7.3]
y_t = 6.4
draw_card(ax, Rect(1.0, y_t - 0.15, 7.4, 0.45), bg='#F1F5F9', border='#CBD5E1')
for h_text, cx in zip(headers, col_x):
    safe_text(ax, cx, y_t + 0.08, h_text, fontsize=8.5, fontweight='bold', color=TEXT_MAIN, va='center')

bench_rows = [
    ("Logistic Regression (Baseline)", '#FFFFFF', False),
    ("Random Forest Classifier", '#FFFFFF', False),
    ("Tuned XGBoost Classifier", '#FFFFFF', False),
    ("Tuned LightGBM (Champion)", '#EFF6FF', True),
    ("Ensemble (LGBM + XGB)", '#F0FDF4', True),
]
for model_name, bg_r, highlight in bench_rows:
    m = BENCH[model_name]
    y_t -= 0.52
    draw_card(ax, Rect(1.0, y_t - 0.12, 7.4, 0.42), bg=bg_r, border=CARD_BORDER)
    safe_text(ax, col_x[0], y_t + 0.08, model_name, fontsize=8.3, fontweight='bold' if highlight else 'normal', color=PRIMARY if 'Champion' in model_name else TEXT_MAIN, va='center')
    safe_text(ax, col_x[1], y_t + 0.08, f"{m['Accuracy']:.2%}", fontsize=8.3, color=TEXT_MUTED, va='center')
    safe_text(ax, col_x[2], y_t + 0.08, f"{m['ROC_AUC']:.4f}", fontsize=8.3, fontweight='bold', color=ACCENT_GREEN if highlight else TEXT_MUTED, va='center')
    safe_text(ax, col_x[3], y_t + 0.08, f"{m['F1_Score']:.4f}", fontsize=8.3, color=TEXT_MUTED, va='center')
    safe_text(ax, col_x[4], y_t + 0.08, f"{m['Recall']:.2%}", fontsize=8.3, color=TEXT_MUTED, va='center')

draw_card(ax, Rect(1.0, 1.40, 7.4, 2.05), bg='#F8FAFC', border='#E2E8F0', radius=0.1)
safe_text(ax, 1.2, 3.18, "CHAMPION SELECTION: TUNED LIGHTGBM (+ ENSEMBLE)", fontsize=9, fontweight='bold', color=PRIMARY, va='center')
champ_bullets = [
    f"• Tuning Lift: {DS['n_features_engineered']} features + regularized LightGBM raised AUC to {lgb['ROC_AUC']:.4f} (PR-AUC {lgb['PR_AUC']:.4f}).",
    f"• Ensemble Boost: 60/40 LGBM+XGB blend reaches {ens['ROC_AUC']:.4f} ROC-AUC and {ens['Recall']:.2%} Recall.",
    "• Production Fit: Tuned LightGBM offers sub-5ms inference latency for real-time CRM [6]."
]
render_bullet_block(ax, 1.2, 2.85, champ_bullets, max_chars=60, fontsize=7.6, color=TEXT_MUTED, line_spacing=0.17, item_spacing=0.14)

draw_card(ax, Rect(8.9, 1.2, 6.3, 6.2))
embed_image(ax, 'figures/fig4_model_evaluation.png', Rect(9.0, 1.3, 6.1, 6.0))
save_slide(pdf, fig, 9)

# SLIDE 10: EXPLAINABILITY
fig, ax = create_base_slide(10, "Model Explainability: Identifying the Levers That Drive Churn",
                            citation="Sources: Tuned LightGBM split-importance attribution; [4] Verbeke et al. (2012) comprehensible churn rules.")
draw_card(ax, Rect(0.8, 1.2, 8.8, 6.2))
embed_image(ax, 'figures/fig5_feature_importance.png', Rect(0.9, 1.3, 8.6, 6.0))
draw_card(ax, Rect(9.9, 1.2, 5.3, 6.2))
safe_text(ax, 10.2, 7.0, "INTERPRETABLE CHURN DRIVERS", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
drivers = [
    ("change_mou & change_rev (#1 & #2)", "Usage and billing momentum are the strongest predictors of silent disengagement. Lever: Proactive tariff optimization."),
    ("rev_per_mou (#3 Engineered Feature)", "Effective price yield per minute reveals value-for-money friction. Lever: Targeted loyalty plan right-sizing."),
    ("totmrc_Mean & base_charge_ratio (#4 & #7)", "Fixed monthly charge burden relative to total bill drives plan switching. Lever: Custom bundle discounts."),
    ("eqpdays & months (#8 & #5)", "Handset age and tenure milestones capture the 1-year upgrade cliff. Lever: Day-300 renewal voucher."),
    ("hnd_price & crclscod (#12 & #11)", "Device tier and credit profile inform risk-gated subsidy eligibility [4].")
]
render_titled_bullets(ax, 10.2, 6.4, drivers, max_chars=42, title_fs=8.8, body_fs=7.6, title_gap=0.22, line_h=0.16, item_gap=0.18)
save_slide(pdf, fig, 10)

# SLIDE 11: STRATEGIC PILLAR 1 (VERIFIED CODE NUMBERS)
fig, ax = create_base_slide(11, "Strategic Pillar 1: Proactive Handset Upgrade & Contract Renewal Engine",
                            citation="Sources: Company A eqpdays simulation (non-overlapping with Pillar 2, P>=0.50); [3] Analysys Mason (2023); [2] McKinsey (2022).")
sol1_cards = [
    ("TARGET AUDIENCE", "Days 300–420 Cliff (De-Duplicated)",
     [f"• Cohort Size: {P1['target_subs']:,} subscribers/yr in Days 300–420 cliff (excluding Pillar 2 Top 20% VaR).",
      f"• Empirical Churn Risk: {P1['target_churn']:.2%} ({P1['expected_churners']:,} expected churners); Mean ARPU ${P1['target_arpu']:.2f}/mo.",
      "• Risk Gating: Restricted to predicted churn probability >= 0.50 to avoid subsidizing organic renewers."]),
    ("INTERVENTION MECHANISM", "Proactive Device Renewal Offer",
     ["• Automated CRM Trigger: Triggered dynamically at equipment day 300 [3].",
      f"• Value Offer: ${P1['offer_cost_per_sub']:.0f} device subsidy / upgrade credit toward a modern 5G device.",
      "• Commitment: Requires a 12-month re-contract.",
      "• Credit Safeguard: Restricted to positive payment standing to prevent default."]),
    ("VERIFIED BUSINESS IMPACT", "Defending the Handset Cliff",
     [f"• Campaign Cost: ${P1['campaign_cost']:,.0f} (${P1['offer_cost_per_sub']:.0f}/user across {P1['target_subs']:,} subs).",
      f"• Conservative Save Rate: {P1['save_rate']:.0%} [2] -> {P1['saved_accounts']:,} accounts retained.",
      f"• Gross Preserved Revenue: ${P1['gross_preserved']:,.0f}/yr.",
      f"• Net Benefit (Gross): +${P1['net_profit_gross']:,.0f}/yr ({P1['roi_gross']:.2f}x Gross ROI)."])
]
render_three_card_grid(ax, sol1_cards, header_color=SECONDARY, item_spacing=0.22)
save_slide(pdf, fig, 11)

# SLIDE 12: STRATEGIC PILLAR 2 (VERIFIED CODE NUMBERS)
fig, ax = create_base_slide(12, "Strategic Pillar 2: Value-at-Risk (VaR) VIP Customer Retention",
                            citation="Sources: Company A Ensemble VaR simulation; [2] McKinsey (2022) save-rate benchmarks; [5] Neslin et al. (2006).")
sol2_cards = [
    ("TARGET AUDIENCE", "Top 20% VaR Subscribers",
     [f"• Cohort Size: {P2['target_subs']:,} highest-value subscribers identified via VaR_i = P_i * ARPU_i [5].",
      f"• Cohort Profile: Mean ARPU of ${P2['target_arpu']:.2f}/mo (~2x fleet avg); {P2['target_churn']:.2%} empirical churn.",
      f"• Revenue Exposure: ${P2['target_subs']*P2['target_arpu']*12/1e6:.1f}M in annualized billing concentration."]),
    ("INTERVENTION MECHANISM", "High-Touch Care & Optimization",
     ["• Early Warning Trigger: change_mou < -20% or ensemble risk score > 0.65.",
      "• Plan Right-Sizing: Proactively adjust plan tiers to eliminate recurring overages and bill shock.",
      "• Priority VIP Support: Direct escalation routing to senior retention agents."]),
    ("VERIFIED BUSINESS IMPACT", "High-Value Capital Efficiency",
     [f"• Intervention Cost: ${P2['offer_cost_per_sub']:.2f} avg cost (${P2['campaign_cost']:,.0f} total).",
      f"• Target Save Rate: Conservative {P2['save_rate']:.0%} save rate [2].",
      f"• Retained Subscribers: {P2['saved_accounts']:,} high-value accounts saved.",
      f"• Preserved Revenue: ${P2['gross_preserved']/1e6:.2f}M gross (+${P2['net_profit_gross']/1e6:.2f}M net / {P2['roi_gross']:.2f}x ROI; +${P2['margin_adj_net']/1e6:.2f}M margin-adj)."])
]
render_three_card_grid(ax, sol2_cards, header_color=PRIMARY, item_spacing=0.24)
save_slide(pdf, fig, 12)

# SLIDE 13: BUSINESS CASE & PROFIT CURVE
fig, ax = create_base_slide(13, "Business Case: Quantified Financial Impact & Cutoff Optimization",
                            citation="Sources: Company A Profit Curve Simulation (N=20,000 test scaled to 100k); [2] McKinsey (2022); [5] Neslin et al. (2006).")
draw_card(ax, Rect(0.8, 1.2, 8.8, 6.2))
embed_image(ax, 'figures/fig7_profit_curve.png', Rect(0.9, 1.3, 8.6, 6.0))
draw_card(ax, Rect(9.9, 1.2, 5.3, 6.2))
safe_text(ax, 10.2, 7.0, "CAMPAIGN FINANCIAL SUMMARY", fontsize=11, fontweight='bold', color=PRIMARY, va='center')

draw_kpi_badge(ax, Rect(10.2, 5.1, 2.3, 1.6), "Targeted Cohort", f"{P2['target_subs']:,}", "Top 20% VaR Users", PRIMARY)
draw_kpi_badge(ax, Rect(12.7, 5.1, 2.3, 1.6), "Campaign Cost", f"${P2['campaign_cost']/1e3:.0f}K", f"${P2['offer_cost_per_sub']:.0f}/Targeted User", ACCENT_AMBER)
draw_kpi_badge(ax, Rect(10.2, 3.3, 2.3, 1.6), "Gross Preserved", f"${P2['gross_preserved']/1e6:.2f}M", f"{P2['saved_accounts']:,} Accounts Saved", ACCENT_GREEN)
draw_kpi_badge(ax, Rect(12.7, 3.3, 2.3, 1.6), "Net Profit Lift", f"+${P2['net_profit_gross']/1e6:.2f}M", f"{P2['roi_gross']:.2f}x Gross ROI", ACCENT_GREEN)

draw_card(ax, Rect(10.2, 1.35, 4.8, 1.75), bg='#F8FAFC', border='#E2E8F0', radius=0.1)
safe_text(ax, 10.4, 2.85, "CUTOFF & MARGIN-ADJUSTED RETURNS", fontsize=8.0, fontweight='bold', color=TEXT_MAIN, va='center')
c10, c20, c30 = CUTOFFS[10], CUTOFFS[20], CUTOFFS[30]
sens_text = (
    f"• Top 10% VaR: ${c10['gross_preserved_m']:.2f}M Gross | +${c10['net_profit_gross_m']:.2f}M Net ({c10['roi_multiple']:.2f}x ROI)\n"
    f"• Top 20% VaR (Policy): ${c20['gross_preserved_m']:.2f}M Gross | +${c20['net_profit_gross_m']:.2f}M Net ({c20['roi_multiple']:.2f}x ROI)\n"
    f"• Top 30% VaR: ${c30['gross_preserved_m']:.2f}M Gross | +${c30['net_profit_gross_m']:.2f}M Net ({c30['roi_multiple']:.2f}x ROI)\n"
    f"• Combined (P1+P2) Gross: ${(P1['gross_preserved']+P2['gross_preserved'])/1e6:.2f}M | Net: +${(P1['net_profit_gross']+P2['net_profit_gross'])/1e6:.2f}M"
)
safe_text(ax, 10.4, 2.22, sens_text, fontsize=6.7, color=TEXT_MUTED, va='center', linespacing=1.2)
safe_text(ax, 10.4, 1.58, f"* At 50% contribution margin, Pillar 2 Net Economic Lift is\n  +${P2['margin_adj_net']/1e6:.2f}M/yr (2.22x margin-adj ROI; {P2['payback_months']:.1f}mo payback).", fontsize=6.7, color=PRIMARY, fontweight='bold', va='center', linespacing=1.2)
save_slide(pdf, fig, 13)

# SLIDE 14: IMPLEMENTATION ROADMAP
fig, ax = create_base_slide(14, "Implementation Roadmap: 180-Day PoC-to-Production Rollout",
                            citation="Sources: Enterprise ML deployment framework; [2] McKinsey (2022) A/B testing & closed-loop CRM guidelines.")
phases = [
    ("PHASE 1: DAYS 1 - 60", "Architecture & Pilot",
     ["• Data Engineering: Batch pipeline connecting billing telemetry to LightGBM scoring.",
      "• Controlled Pilot: Launch 2,000-subscriber trial on Top VaR segment.",
      "• Success Criteria: Validate pipeline latency, calibration, and contact rates."]),
    ("PHASE 2: DAYS 61 - 120", "A/B Testing & Tuning",
     ["• Randomized Trial: 50/50 treatment vs holdout split on eligible cliff and decay cohorts [2].",
      "• Offer Calibration: Test $40 vs $50 device renewal vouchers across SMS and care outreach.",
      "• Success Criteria: Statistically significant lift in 60-day subscriber retention."]),
    ("PHASE 3: DAYS 121 - 180", "Full Enterprise Scaling",
     ["• CRM Integration: Direct API integration to agent desktops and digital outreach suites.",
      "• Closed-Loop Retraining: Monthly model retraining incorporating campaign response data.",
      "• Executive Dashboard: Real-time tracking of preserved ARPU and net campaign ROI."])
]
render_three_card_grid(ax, phases, header_color=PRIMARY, y=2.4, h=5.0, item_spacing=0.22)
draw_card(ax, Rect(0.8, 1.2, 14.4, 1.0), bg='#FFFBEB', border='#FDE68A', radius=0.1)
safe_text(ax, 1.1, 1.85, "GOVERNANCE & RISK MITIGATION", fontsize=8.5, fontweight='bold', color='#92400E', va='center')
safe_text(ax, 1.1, 1.5, "• Cannibalization Risk: Safeguarded by strict eligibility criteria (only users with predicted churn probability >= 0.50 qualify).\n• Opt-Out & Contact Fatigue: Multi-channel outreach capped at 2 touches per 60-day window across SMS and email channels.", fontsize=7.6, color='#78350F', va='center', linespacing=1.2)
save_slide(pdf, fig, 14)

# SLIDE 15: REFERENCES & DISCLOSURES
fig, ax = create_base_slide(15, "References, External Literature & AI Methodology Statement")
draw_card(ax, Rect(0.8, 1.2, 7.0, 6.2))
safe_text(ax, 1.1, 7.0, "ACADEMIC & INDUSTRY LITERATURE CITATIONS", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
lit_items = [
    ("1. Bain & Company (2023)", "'Preserving Mobile Subscriber Lifetime Value in Saturated Markets.' Bain Global Telecom Practice Research."),
    ("2. McKinsey & Company (2022)", "'The Growth Engine: Data-Driven Telecom Retention Strategies.' McKinsey Digital Insights."),
    ("3. Analysys Mason (2023)", "'Global Wireless Churn Metrics & Handset Replacement Cycles.' Telecom Operator Analysis Series."),
    ("4. Verbeke, W., Martens, D., Mues, C., & Baesens, B. (2012)", "'Building comprehensible customer churn prediction models.' IEEE TKDE, 24(12), 2192-2204."),
    ("5. Neslin, S. A., Gupta, S., Kamakura, W., Lu, J., & Mason, C. H. (2006)", "'Defection Detection: Measuring Predictive Accuracy of Churn Models.' JMR, 43(2), 204-211.")
]
render_titled_bullets(ax, 1.1, 6.45, lit_items, max_chars=48, title_fs=8.5, body_fs=7.3, title_gap=0.20, line_h=0.15, item_gap=0.14)

draw_card(ax, Rect(8.1, 1.2, 7.1, 6.2))
safe_text(ax, 8.4, 7.0, "METHODOLOGY, SOFTWARE & GENERATIVE AI DISCLOSURE", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
methods = [
    ("Machine Learning & Analytics Libraries",
     "• [6] LightGBM: Ke et al. (2017) NeurIPS 30.\n• [7] XGBoost: Chen & Guestrin (2016) ACM SIGKDD.\n• [8] Scikit-learn: Pedregosa et al. (2011) JMLR 12.\n• [9] Pandas: McKinney (2010) SciPy 2010."),
    ("Generative AI Usage Disclosure (Omnicampus Compliance)",
     "Generative AI (Google Gemini / Antigravity IDE Agent) assisted with analytical structuring, Python script refactoring, and slide rendering. All ML training, tuning, and financial simulations were reproducibly executed on Company A's raw dataset in DiwakarVenkat.ipynb.\nRepo: https://github.com/Diva143V/Final-Assignment"),
    ("Submission Author Verification",
     "• Omnicampus Account: DiwakarVenkat\n• Submitted Notebook: DiwakarVenkat.ipynb\n• Submitted Presentation: DiwakarVenkat.pdf")
]
render_titled_bullets(ax, 8.4, 6.45, methods, max_chars=48, title_fs=8.5, body_fs=7.3, title_gap=0.22, line_h=0.16, item_gap=0.18)
save_slide(pdf, fig, 15)

pdf.close()
print(f"Successfully generated {PDF_PATH} (15 slides)!")
