"""Generate the 15-slide executive PDF presentation from verified metrics."""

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
CV = METRICS['cv']
BENCH = {row['Model Name']: row for row in METRICS['benchmarks']}
P1_50 = METRICS['financials_pillar1_50']
P1_20 = METRICS['financials_pillar1_20']
P2 = METRICS['financials_top20']
SENS = METRICS['sensitivity_matrix']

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
    safe_text(ax, rect.x + rect.w / 2, rect.y + rect.h * 0.74, title.upper(), fontsize=8.5, fontweight='bold', color=TEXT_MUTED, ha='center', va='center', zorder=2)
    safe_text(ax, rect.x + rect.w / 2, rect.y + rect.h * 0.44, value, fontsize=18, fontweight='bold', color=val_color, ha='center', va='center', zorder=2)
    if subtitle:
        safe_text(ax, rect.x + rect.w / 2, rect.y + rect.h * 0.17, subtitle, fontsize=7.8, color=TEXT_MUTED, ha='center', va='center', zorder=2)


def embed_image(ax, img_path, rect):
    if os.path.exists(img_path):
        img = plt.imread(img_path)
        ax.imshow(img, extent=[rect.x, rect.x + rect.w, rect.y, rect.y + rect.h], aspect='auto', zorder=2)


def render_bullet_block(ax, x, y, bullets, max_chars, fontsize=9.2, color=TEXT_MUTED, line_spacing=0.22, item_spacing=0.26):
    curr_y = y
    for bullet in bullets:
        wrapped = wrap_text(bullet, max_chars)
        num_lines = wrapped.count('\n') + 1
        safe_text(ax, x, curr_y, wrapped, fontsize=fontsize, color=color, va='top', linespacing=1.25)
        curr_y -= (num_lines * line_spacing + item_spacing)
    return curr_y


def render_titled_bullets(ax, x, y_start, items, max_chars=36, title_fs=10.2, body_fs=9.0, title_gap=0.25, line_h=0.21, item_gap=0.28):
    curr_y = y_start
    for title, body in items:
        safe_text(ax, x, curr_y, f"• {title}:", fontsize=title_fs, fontweight='bold', color=TEXT_MAIN, va='top')
        wrapped = wrap_text(body, max_chars=max_chars)
        safe_text(ax, x, curr_y - title_gap, wrapped, fontsize=body_fs, color=TEXT_MUTED, va='top', linespacing=1.22)
        num_lines = wrapped.count('\n') + 1
        curr_y -= (title_gap + 0.06 + num_lines * line_h + item_gap)


def render_three_card_grid(ax, cards, header_color=PRIMARY, y=1.3, h=6.1, item_spacing=0.28):
    for idx, (title, subtitle, points) in enumerate(cards):
        rect = Rect(0.8 + idx * 4.9, y, 4.65, h)
        draw_card(ax, rect, bg=CARD_BG, border=CARD_BORDER, radius=0.15)
        draw_card(ax, Rect(rect.x, rect.y + rect.h - 0.72, rect.w, 0.72), bg=header_color, border=header_color, radius=0.15)
        safe_text(ax, rect.x + rect.w / 2, rect.y + rect.h - 0.36, title, fontsize=10.0, fontweight='bold', color='#FFFFFF', ha='center', va='center')
        safe_text(ax, rect.x + 0.28, rect.y + rect.h - 1.10, subtitle, fontsize=11.5, fontweight='bold', color=TEXT_MAIN, va='center')
        render_bullet_block(ax, rect.x + 0.28, rect.y + rect.h - 1.55, points, max_chars=34, fontsize=9.2, color=TEXT_MUTED, line_spacing=0.22, item_spacing=item_spacing)


def create_base_slide(slide_num, title, citation="", category="GCI WORLD 2026 | FINAL ASSIGNMENT PoC PROPOSAL"):
    fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    ax.axis('off')

    safe_text(ax, 0.8, 8.45, category.upper(), fontsize=9.2, fontweight='bold', color=SECONDARY, va='center')
    safe_text(ax, 0.8, 8.05, title, fontsize=18.5, fontweight='bold', color=TEXT_MAIN, va='center')
    ax.plot([0.8, 15.2], [7.7, 7.7], color=CARD_BORDER, lw=1.2)

    if citation:
        safe_text(ax, 0.8, 0.85, citation, fontsize=7.8, color=TEXT_MUTED, va='center', style='italic')

    ax.plot([0.8, 15.2], [0.62, 0.62], color=CARD_BORDER, lw=0.8)
    safe_text(ax, 0.8, 0.36, "Company A Telecom Churn Analytics & PoC Business Proposal", fontsize=8.8, color=TEXT_MUTED, va='center')
    safe_text(ax, 8.0, 0.36, "Confidential | Prepared for Client Leadership", fontsize=8.8, color=TEXT_LIGHT, ha='center', va='center')
    safe_text(ax, 15.2, 0.36, f"Slide {slide_num} of 15", fontsize=9.2, fontweight='bold', color=TEXT_MAIN, ha='right', va='center')
    return fig, ax


def save_slide(pdf, fig, _slide_num):
    pdf.savefig(fig)
    plt.close(fig)


print("Building 15 readable, audit-compliant slides...")
pdf = PdfPages(PDF_PATH)
lgb = BENCH['LightGBM (Preferred)']

# SLIDE 1: TITLE
fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=DPI)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_facecolor('#0B1329')
ax.set_xlim(0, 16)
ax.set_ylim(0, 9)
ax.axis('off')

draw_card(ax, Rect(0.8, 0.8, 14.4, 7.4), bg='#111C44', border='#1E293B', lw=1.5, radius=0.25)
draw_card(ax, Rect(1.2, 5.8, 13.6, 0.05), bg=SECONDARY, border=SECONDARY)
safe_text(ax, 1.5, 6.8, "PROOF OF CONCEPT (PoC) BUSINESS PROPOSAL", fontsize=11.5, fontweight='bold', color='#60A5FA', va='center')
safe_text(ax, 1.5, 5.0, "Data-Driven Subscriber Retention &\nValue-at-Risk Lifecycle Management", fontsize=28, fontweight='bold', color='#FFFFFF', va='center', linespacing=1.2)
safe_text(ax, 1.5, 3.6, f"Protecting ${P2['gross_preserved']/1e6:.2f}M in Gross Billing (+${P2['margin_adj_net']/1e6:.2f}M Margin-Adjusted Net Lift)", fontsize=13.5, color='#94A3B8', va='center')

draw_card(ax, Rect(1.5, 1.3, 13.0, 1.6), bg='#1E293B', border='#334155', radius=0.15)
safe_text(ax, 2.0, 2.2, "AUTHOR & SUBMISSION", fontsize=9, fontweight='bold', color='#60A5FA', va='center')
safe_text(ax, 2.0, 1.8, "Diwakar Venkat (Omnicampus: DiwakarVenkat)", fontsize=11.5, fontweight='bold', color='#FFFFFF', va='center')
safe_text(ax, 2.0, 1.48, "Telecom Analytics Strategy Practice | Final Assignment", fontsize=10, color='#CBD5E1', va='center')
safe_text(ax, 10.2, 2.2, "ENGAGEMENT CONTEXT", fontsize=9, fontweight='bold', color='#60A5FA', va='center')
safe_text(ax, 10.2, 1.8, "Client: Company A (Wireless Operator)", fontsize=10.5, color='#FFFFFF', va='center')
safe_text(ax, 10.2, 1.48, f"Scope: {DS['total_customers']:,} Subscribers (31–60d Window)", fontsize=10, color='#CBD5E1', va='center')
save_slide(pdf, fig, 1)

# SLIDE 2: EXECUTIVE SUMMARY (Compact cards + Decision Banner)
fig, ax = create_base_slide(2, "Executive Summary: Prioritizing Value-at-Risk Over Blanket Retention",
                            citation="Sources: Company A Dataset (N=100,000); [1] Reichheld & Sasser (1990) HBR; [3] Ascarza (2018) JMR; [7] Ke et al. (2017).")
pillars = [
    ("1. CLIENT CRISIS", "Acute Churn Exposure",
     [f"• {DS['overall_churn_rate']:.1%} churn in 31–60d window (${DS['churned_monthly_rev']/1e6:.2f}M/mo at risk).",
      "• Zero predictive modeling in place today.",
      "• Blanket retention wastes spend on low-ARPU users."],
     ACCENT_RED, '#FEF2F2', '#FCA5A5'),
    ("2. DATA & ML SIGNAL", "Key Behavioral Levers",
     ["• Aging Risk: Churn jumps from 37.6% to 55.1% past Month 9.",
      "• Usage Drop: Churners lose -22.8% MOU pre-exit.",
      f"• LightGBM (Preferred): {lgb['ROC_AUC']:.3f} AUC ({CV['lgbm_cv_mean_auc']:.3f} CV)."],
     SECONDARY, '#EFF6FF', '#93C5FD'),
    ("3. STRATEGY", "Value-First Execution",
     ["• Pillar 2 (Primary): Top 20% VaR VIP retention ($45/sub).",
      "• Pillar 1 (Secondary): Cliff users need <=$20 digital credit.",
      "• $50 hardware vouchers lose -$155K on 50% margin."],
     PRIMARY, '#F8FAFC', CARD_BORDER),
    ("4. FINANCIAL CASE", "Margin-Consistent ROI",
     [f"• Pillar 2: +${P2['margin_adj_net']/1e6:.2f}M margin-adj net ({P2['roi_margin_adj']:.2f}x ROI).",
      f"• Gross Billing Saved: ${P2['gross_preserved']/1e6:.2f}M ({P2['saved_accounts']:,} saves).",
      f"• Break-even Save Rate: {P2['breakeven_save_rate']:.1%} (vs 25% assumption)."],
     ACCENT_GREEN, '#ECFDF5', '#6EE7B7')
]
for idx, (tag, heading, bullets, accent_col, bg_col, b_col) in enumerate(pillars):
    rect = Rect(0.8 + idx * 3.65, 2.65, 3.45, 4.75)
    draw_card(ax, rect, bg=bg_col, border=b_col, radius=0.15)
    draw_card(ax, Rect(rect.x, rect.y + rect.h - 0.70, rect.w, 0.70), bg=accent_col, border=accent_col, radius=0.15)
    safe_text(ax, rect.x + rect.w / 2, rect.y + rect.h - 0.35, tag, fontsize=9.8, fontweight='bold', color='#FFFFFF', ha='center', va='center')
    safe_text(ax, rect.x + 0.22, rect.y + rect.h - 1.08, heading, fontsize=11.0, fontweight='bold', color=TEXT_MAIN, va='center')
    render_bullet_block(ax, rect.x + 0.22, rect.y + rect.h - 1.48, bullets, max_chars=28, fontsize=9.2, color=TEXT_MUTED, line_spacing=0.22, item_spacing=0.24)

draw_card(ax, Rect(0.8, 1.25, 14.4, 1.15), bg='#EFF6FF', border='#93C5FD', radius=0.12)
safe_text(ax, 1.1, 2.02, "EXECUTIVE RECOMMENDATION", fontsize=9.5, fontweight='bold', color=PRIMARY, va='center')
safe_text(ax, 1.1, 1.62, f"Deploy Pillar 2 (Top 20% VaR) immediately for +${P2['margin_adj_net']/1e6:.2f}M/yr margin-adjusted net lift (11.2% break-even), and A/B test Pillar 1 ONLY with a <=$20 digital credit [3].", fontsize=9.2, color=TEXT_MAIN, va='center')
save_slide(pdf, fig, 2)

# SLIDE 3: MARKET ANALYSIS (100% Verifiable Sources)
fig, ax = create_base_slide(3, "Market Context: Telecom Retention Economics & Benchmarks",
                            citation="Sources: [1] Reichheld & Sasser (1990) HBR; [2] Gallo (2014) HBR; [3] Ascarza (2018) JMR; [4] Verizon Reports (2024–25).")
draw_card(ax, Rect(0.8, 1.2, 7.0, 6.2))
safe_text(ax, 1.2, 7.0, "ESTABLISHED INDUSTRY PRINCIPLES", fontsize=12, fontweight='bold', color=PRIMARY, va='center')
trends = [
    ("1. Acquisition vs. Retention Cost Gap (5x–25x)",
     "HBR research shows acquiring a new customer costs 5x to 25x more than retaining an existing one [2], creating severe margin drag when churn runs high."),
    ("2. Profit Leverage of Retention (+25% to +85%)",
     "Reducing customer defections by 5 percentage points increases service-sector profits by 25% to 85%+ as tenure lowers cost-to-serve [1]."),
    ("3. Holdout & Uplift Discipline Over Raw Risk",
     "Field experiments prove targeting purely by churn risk can waste incentives on 'never-saved' users; holdout RCTs and value gating are essential [3].")
]
render_titled_bullets(ax, 1.2, 6.35, trends, max_chars=46, title_fs=10.5, body_fs=9.2, title_gap=0.28, line_h=0.22, item_gap=0.38)

draw_card(ax, Rect(8.1, 1.2, 7.1, 6.2))
safe_text(ax, 8.4, 7.0, "VERIFIABLE TELECOM BENCHMARKS", fontsize=12, fontweight='bold', color=PRIMARY, va='center')
draw_kpi_badge(ax, Rect(8.4, 4.9, 3.1, 1.7), "US Postpaid Churn", "0.8% - 1.1%", "Monthly (Verizon/AT&T/T-Mo [4])", val_color=ACCENT_GREEN)
draw_kpi_badge(ax, Rect(11.8, 4.9, 3.1, 1.7), "Acquisition Multiplier", "5x - 25x", "Cost vs Retention (HBR [2])", val_color=PRIMARY)
draw_kpi_badge(ax, Rect(8.4, 2.9, 3.1, 1.7), "5% Retention Lift", "+25% - 85%", "Profit Impact (HBR [1])", val_color=ACCENT_GREEN)
draw_kpi_badge(ax, Rect(11.8, 2.9, 3.1, 1.7), "Retention Futility", "RCT Holdouts", "Required to Prove Uplift (JMR [3])", val_color=SECONDARY)
draw_card(ax, Rect(8.4, 1.4, 6.5, 1.25), bg='#F8FAFC', border='#E2E8F0', radius=0.1)
safe_text(ax, 8.6, 2.35, "NOTE ON PoC FINANCIAL ASSUMPTIONS", fontsize=8.5, fontweight='bold', color=TEXT_MAIN, va='center')
safe_text(ax, 8.6, 1.95, "Campaign unit costs ($45 / $50 / $20), 25% save rate, and 50% operating margin are explicit\nPoC planning assumptions—not cited benchmarks—tested via Break-Even & Sensitivity (Slide 13).", fontsize=7.8, color=TEXT_MUTED, va='top', linespacing=1.25)
save_slide(pdf, fig, 3)

# SLIDE 4: CURRENT STATE (Stock vs Flow Fixed)
fig, ax = create_base_slide(4, "Company A Baseline: $2.87M/Month Billing Exposure in Churning Cohort",
                            citation="Sources: Company A Internal Dataset (Client.csv + Record.csv, N=100,000); [4] Verizon Quarterly Reports (2024–25).")
draw_kpi_badge(ax, Rect(0.8, 5.7, 3.3, 1.7), "Active Subscribers", f"{DS['total_customers']:,}", "Merged Relational Base", PRIMARY)
draw_kpi_badge(ax, Rect(4.4, 5.7, 3.3, 1.7), "Monthly Billing Base", f"${DS['total_monthly_rev']/1e6:.2f}M", f"Annualized Run-Rate: ${DS['annualized_rev_run_rate']/1e6:.2f}M", PRIMARY)
draw_kpi_badge(ax, Rect(8.0, 5.7, 3.3, 1.7), "31–60d Window Churn", f"{DS['overall_churn_rate']:.2%}", "Balanced Snapshot Sample", ACCENT_RED)
draw_kpi_badge(ax, Rect(11.6, 5.7, 3.6, 1.7), "Churned Cohort Billing", f"${DS['churned_rev_run_rate']/1e6:.2f}M", f"${DS['churned_monthly_rev']/1e6:.2f}M/mo Annualized Run-Rate", ACCENT_RED)

draw_card(ax, Rect(0.8, 1.2, 6.9, 4.2))
safe_text(ax, 1.1, 5.05, "CLARIFYING THE CHURN EXPOSURE", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
bullets_s4 = [
    "• Snapshot Window: 49.56% reflects churn inside the 31–60 day evaluation window (not a steady 4.1%/mo rate).",
    f"• Monthly At-Risk Flow: Churned accounts represent ${DS['churned_monthly_rev']/1e6:.2f}M/month (${DS['churned_rev_run_rate']/1e6:.2f}M annualized run-rate if unreplaced).",
    "• Strategic Imperative: Focus retention spend on high-ARPU at-risk accounts rather than low-margin volume."
]
render_bullet_block(ax, 1.1, 4.55, bullets_s4, max_chars=42, fontsize=9.0, color=TEXT_MUTED, line_spacing=0.22, item_spacing=0.24)

draw_card(ax, Rect(8.0, 1.2, 7.2, 4.2))
safe_text(ax, 8.3, 5.05, "MONTHLY BILLING EXPOSURE ($ MILLIONS / MO)", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
ax_sub = fig.add_axes([0.53, 0.17, 0.40, 0.33])
vals_rev = [(DS['total_monthly_rev'] - DS['churned_monthly_rev'])/1e6, DS['churned_monthly_rev']/1e6]
ax_sub.barh(['Retained Cohort\n($2.98M/mo)', 'Churned Cohort\n($2.87M/mo)'], vals_rev, color=[SECONDARY, ACCENT_RED], height=0.45)
ax_sub.set_xlim(0, 4.2)
for idx, val in enumerate(vals_rev):
    ax_sub.text(val + 0.08, idx, f"${val:.2f}M/mo ({val/(DS['total_monthly_rev']/1e6)*100:.1f}%)", va='center', fontweight='bold', fontsize=10)
ax_sub.set_xlabel('Monthly Billing ($ Millions)', fontsize=10, fontweight='bold')
ax_sub.spines['top'].set_visible(False)
ax_sub.spines['right'].set_visible(False)
save_slide(pdf, fig, 4)

# SLIDE 5: EDA 1 (Honest 55.1% / 58.5% / 59.3% numbers)
fig, ax = create_base_slide(5, "EDA Insight 1: Equipment Aging Past Month 9 Elevates Churn Risk",
                            citation="Source: Company A Record.csv / Client.csv EDA (N=100,000; 300–420d window = 23,807 subs at 58.46% churn).")
draw_card(ax, Rect(0.8, 1.2, 8.8, 6.2))
embed_image(ax, 'figures/fig2_equipment_cliff.png', Rect(0.9, 1.3, 8.6, 6.0))
draw_card(ax, Rect(9.9, 1.2, 5.3, 6.2))
safe_text(ax, 10.2, 7.0, "EQUIPMENT LIFECYCLE FINDINGS", fontsize=11.5, fontweight='bold', color=PRIMARY, va='center')
insights_s5 = [
    ("Post-9m Step-Up (+17.5 pp)", "Churn rises from 37.6% (6–9m) to 55.1% (9–12m), reaching 58.5% inside days 300–420 (23,807 users)."),
    ("Persistent Aging Risk (59.3%)", "Unlike a one-time spike, churn stays above 53% past Month 12 and peaks at 59.3% for 26m+ devices."),
    ("Commercial Implication", "Low-ARPU aging cohorts cannot support $50 subsidies; offers must be margin-gated or digital-only.")
]
render_titled_bullets(ax, 10.2, 6.35, insights_s5, max_chars=34, title_fs=10.0, body_fs=9.0, title_gap=0.25, line_h=0.21, item_gap=0.35)
save_slide(pdf, fig, 5)

# SLIDE 6: EDA 2
fig, ax = create_base_slide(6, "EDA Insight 2: Pre-Churn Usage Velocity Decay (change_mou)",
                            citation="Source: Company A Record.csv EDA (N=100,000; change_mou = % change in MOU vs. prior 3-month average).")
draw_card(ax, Rect(0.8, 1.2, 8.8, 6.2))
embed_image(ax, 'figures/fig3_usage_decay.png', Rect(0.9, 1.3, 8.6, 6.0))
draw_card(ax, Rect(9.9, 1.2, 5.3, 6.2))
safe_text(ax, 10.2, 7.0, "USAGE DECAY AS EARLY WARNING", fontsize=11.5, fontweight='bold', color=PRIMARY, va='center')
insights_s6 = [
    ("-22.8% Pre-Churn Drop", "Future churners show a -22.8% decline in minutes of use vs. -5.3% for retained customers."),
    ("Silent SIM Migration", "Subscribers shift voice and data traffic to alternatives weeks before formally cancelling."),
    ("Proactive CRM Trigger", "Flagging change_mou < -20% enables care outreach and tariff right-sizing 30–60 days early.")
]
render_titled_bullets(ax, 10.2, 6.35, insights_s6, max_chars=34, title_fs=10.0, body_fs=9.0, title_gap=0.25, line_h=0.21, item_gap=0.35)
save_slide(pdf, fig, 6)

# SLIDE 7: EDA 3
fig, ax = create_base_slide(7, "EDA Insight 3: Revenue Asymmetry & Value-at-Risk (VaR)",
                            citation="Sources: Company A Record.csv EDA; [6] Neslin et al. (2006) JMR value-based churn targeting.")
draw_card(ax, Rect(0.8, 1.2, 8.8, 6.2))
embed_image(ax, 'figures/fig1_revenue_deciles.png', Rect(0.9, 1.3, 8.6, 6.0))
draw_card(ax, Rect(9.9, 1.2, 5.3, 6.2))
safe_text(ax, 10.2, 7.0, "THE VALUE-AT-RISK THESIS", fontsize=11.5, fontweight='bold', color=PRIMARY, va='center')
insights_s7 = [
    ("Top 20% = 42.3% Billing", "Decile 10 averages $157.87/mo vs. Decile 1 at $15.23/mo—a 10x difference in account value."),
    ("Uniform Churn (~48–54%)", "High-value accounts churn at virtually the same rate as bottom-decile accounts."),
    ("VaR Prioritization", "Ranking by P(Churn) x ARPU lifts target churn from 48.4% (ARPU-only) to 57.5% at $115.97 ARPU [6].")
]
render_titled_bullets(ax, 10.2, 6.35, insights_s7, max_chars=34, title_fs=10.0, body_fs=9.0, title_gap=0.25, line_h=0.21, item_gap=0.35)
save_slide(pdf, fig, 7)

# SLIDE 8: ML ARCHITECTURE
fig, ax = create_base_slide(8, "Machine Learning Architecture: Leakage-Free Pipeline & CV",
                            citation="Sources: [6] Neslin et al. (2006); [7] Ke et al. (2017) LightGBM; [9] Pedregosa et al. (2011) Scikit-learn.")
steps_s8 = [
    ("1. LEAKAGE CONTROL", "Split Before Featurization",
     ["• Stratified 80/20 split (80k train, 20k test) executed FIRST.",
      "• Imputers, encoders, and scalers fitted strictly on Train [9].",
      "• var_score excluded from inputs; applied post-scoring only."]),
    ("2. FEATURE ENGINEERING", f"{DS['n_features_engineered']} Clean Features",
     ["• Engineered 19 domain features (usage decay, bill shock, failure rates).",
      "• Yield ratios rev_per_mou (#3) and base_charge_ratio (#7) drove lift.",
      "• Zero post-churn or target leakage fields included."]),
    ("3. VALIDATION DESIGN", "5-Fold CV + Hold-Out",
     ["• 5-fold Stratified CV on Train confirms stability (0.6975 +/- 0.0048 AUC).",
      "• Single hold-out split (N=20,000) used for final model comparison.",
      "• Primary Metric: ROC-AUC & PR-AUC for rank-order VaR targeting [6]."])
]
render_three_card_grid(ax, steps_s8, header_color=PRIMARY, item_spacing=0.32)
save_slide(pdf, fig, 8)

# SLIDE 9: BENCHMARK (Honest naming + 5-fold CV + legible chart)
fig, ax = create_base_slide(9, "Model Benchmarking: LightGBM (Preferred) vs. XGBoost",
                            citation="Sources: Single 80/20 hold-out split (N=20,000) + 5-fold CV; [7] Ke et al. (2017); [8] Chen & Guestrin (2016); [9] Scikit-learn.")
draw_card(ax, Rect(0.8, 1.2, 7.8, 6.2))
safe_text(ax, 1.1, 7.0, "HOLD-OUT TEST BENCHMARK (N=20,000)", fontsize=11, fontweight='bold', color=PRIMARY, va='center')

headers = ['Model Architecture', 'Accuracy', 'ROC-AUC', 'F1-Score', 'Recall']
col_x = [1.1, 4.0, 5.1, 6.2, 7.3]
y_t = 6.4
draw_card(ax, Rect(1.0, y_t - 0.15, 7.4, 0.48), bg='#F1F5F9', border='#CBD5E1')
for h_text, cx in zip(headers, col_x):
    safe_text(ax, cx, y_t + 0.08, h_text, fontsize=9.0, fontweight='bold', color=TEXT_MAIN, va='center')

bench_rows = [
    ("Logistic Regression (Baseline)", '#FFFFFF', False),
    ("Random Forest Classifier", '#FFFFFF', False),
    ("XGBoost (Regularized)", '#FFFFFF', False),
    ("LightGBM (Preferred)", '#EFF6FF', True),
]
for model_name, bg_r, highlight in bench_rows:
    m = BENCH[model_name]
    y_t -= 0.62
    draw_card(ax, Rect(1.0, y_t - 0.14, 7.4, 0.48), bg=bg_r, border=CARD_BORDER)
    safe_text(ax, col_x[0], y_t + 0.10, model_name, fontsize=9.0, fontweight='bold' if highlight else 'normal', color=PRIMARY if highlight else TEXT_MAIN, va='center')
    safe_text(ax, col_x[1], y_t + 0.10, f"{m['Accuracy']:.2%}", fontsize=9.0, color=TEXT_MUTED, va='center')
    safe_text(ax, col_x[2], y_t + 0.10, f"{m['ROC_AUC']:.4f}", fontsize=9.0, fontweight='bold', color=ACCENT_GREEN if highlight else TEXT_MUTED, va='center')
    safe_text(ax, col_x[3], y_t + 0.10, f"{m['F1_Score']:.4f}", fontsize=9.0, color=TEXT_MUTED, va='center')
    safe_text(ax, col_x[4], y_t + 0.10, f"{m['Recall']:.2%}", fontsize=9.0, color=TEXT_MUTED, va='center')

draw_card(ax, Rect(1.0, 1.40, 7.4, 2.25), bg='#F8FAFC', border='#E2E8F0', radius=0.1)
safe_text(ax, 1.2, 3.35, "MODEL SELECTION: LIGHTGBM (PREFERRED)", fontsize=9.5, fontweight='bold', color=PRIMARY, va='center')
champ_bullets = [
    f"• Statistical Parity: Indistinguishable from XGBoost on AUC ({lgb['ROC_AUC']:.4f} vs {BENCH['XGBoost (Regularized)']['ROC_AUC']:.4f}, within +/-{CV['lgbm_cv_std_auc']:.4f} CV noise).",
    f"• 5-Fold CV Stability: {CV['lgbm_cv_mean_auc']:.4f} +/- {CV['lgbm_cv_std_auc']:.4f} ROC-AUC ({lgb['PR_AUC']:.4f} PR-AUC).",
    "• Operational Advantage: Preferred for faster training and CRM inference [7]."
]
render_bullet_block(ax, 1.2, 2.98, champ_bullets, max_chars=56, fontsize=8.4, color=TEXT_MUTED, line_spacing=0.20, item_spacing=0.18)

draw_card(ax, Rect(8.9, 1.2, 6.3, 6.2))
embed_image(ax, 'figures/fig4_model_evaluation.png', Rect(9.0, 1.3, 6.1, 6.0))
save_slide(pdf, fig, 9)

# SLIDE 10: EXPLAINABILITY
fig, ax = create_base_slide(10, "Model Explainability: Top Behavioral & Pricing Drivers",
                            citation="Sources: LightGBM split attribution; [5] Verbeke et al. (2012) IEEE TKDE comprehensible churn modeling.")
draw_card(ax, Rect(0.8, 1.2, 8.8, 6.2))
embed_image(ax, 'figures/fig5_feature_importance.png', Rect(0.9, 1.3, 8.6, 6.0))
draw_card(ax, Rect(9.9, 1.2, 5.3, 6.2))
safe_text(ax, 10.2, 7.0, "ACTIONABLE BUSINESS LEVERS", fontsize=11.5, fontweight='bold', color=PRIMARY, va='center')
drivers = [
    ("Usage & Bill Momentum (#1, #2)", "change_mou and change_rev capture silent disengagement 30–60 days before exit."),
    ("Effective Yield (#3, #7)", "Engineered rev_per_mou and base_charge_ratio signal tariff mismatch / overage shock."),
    ("Equipment Age & Tenure (#8, #5)", "eqpdays and months confirm post-Month-9 aging churn elevation."),
    ("Device Tier & Credit (#12, #11)", "hnd_price and crclscod guide risk-gated subsidy eligibility [5].")
]
render_titled_bullets(ax, 10.2, 6.35, drivers, max_chars=34, title_fs=9.8, body_fs=8.8, title_gap=0.24, line_h=0.20, item_gap=0.28)
save_slide(pdf, fig, 10)

# SLIDE 11: STRATEGIC PILLAR 1 (Compact cards + Equal-Save-Rate Caveat Banner)
fig, ax = create_base_slide(11, "Strategic Pillar 1: Why $50 Hardware Vouchers Fail & Digital Redesign",
                            citation="Sources: Company A non-overlapping cliff cohort (eqpdays 300–420, P>=0.50); PoC assumptions: 25% save rate, 50% margin.")
sol1_cards = [
    ("TARGET AUDIENCE", "Cliff Cohort (De-Duplicated)",
     [f"• Size: {P1_50['target_subs']:,} users/yr in Days 300–420 (excl. Pillar 2).",
      f"• Profile: {P1_50['target_churn']:.1%} churn, low ARPU (${P1_50['target_arpu']:.2f}/mo).",
      "• Risk Gate: Restricted to P(Churn) >= 0.50."]),
    ("UNIT-ECONOMICS AUDIT", "$50 Voucher Destroys Value",
     [f"• Cost: ${P1_50['campaign_cost']:,.0f} ($50/sub) -> Gross ${P1_50['gross_preserved']:,.0f}.",
      f"• At 50% Margin: Contribution = ${P1_50['gross_preserved']*0.5:,.0f}.",
      f"• Net Margin-Adj Loss: -${abs(P1_50['margin_adj_net']):,.0f} (BE: {P1_50['breakeven_save_rate']:.1%})."]),
    ("REDESIGNED SOLUTION", "<=$20 Digital-Only Credit",
     [f"• Cut Cost to $20/sub (${P1_20['campaign_cost']:,.0f} total) via SMS/app.",
      f"• At 50% Margin: +${P1_20['margin_adj_net']:,.0f} Net Lift ({P1_20['roi_margin_adj']:.2f}x ROI).",
      f"• Break-even drops from {P1_50['breakeven_save_rate']:.1%} to {P1_20['breakeven_save_rate']:.1%}."])
]
render_three_card_grid(ax, sol1_cards, header_color=ACCENT_AMBER, y=2.65, h=4.75, item_spacing=0.22)
draw_card(ax, Rect(0.8, 1.25, 14.4, 1.15), bg='#FFFBEB', border='#FDE68A', radius=0.12)
safe_text(ax, 1.1, 2.02, "EQUAL-SAVE-RATE CAVEAT & PILOT REQUIREMENT", fontsize=9.5, fontweight='bold', color='#92400E', va='center')
safe_text(ax, 1.1, 1.62, "The +$213,407 projection assumes a $20 digital credit matches a $50 voucher's 25% save rate. At a more conservative 15% save rate, margin-adjusted lift falls to +$0.03M (see Slide 13).", fontsize=9.0, color='#78350F', va='center')
save_slide(pdf, fig, 11)

# SLIDE 12: STRATEGIC PILLAR 2 (Primary Recommendation)
fig, ax = create_base_slide(12, "Strategic Pillar 2 (Primary): Value-at-Risk VIP Retention",
                            citation="Sources: Company A Top 20% VaR simulation; [3] Ascarza (2018) JMR; [6] Neslin et al. (2006) JMR.")
sol2_cards = [
    ("TARGET AUDIENCE", "Top 20% VaR Subscribers",
     [f"• Size: {P2['target_subs']:,} high-value users via VaR = P(Churn) x ARPU [6].",
      f"• Profile: ${P2['target_arpu']:.2f}/mo ARPU (~2x avg); {P2['target_churn']:.1%} churn.",
      "• Model Lift: +9.1 pp churn concentration over ARPU-only ranking."]),
    ("INTERVENTION", "Proactive Right-Sizing & Care",
     ["• Early Trigger: change_mou < -20% or top 20% VaR rank.",
      "• Tariff Optimization: Eliminate recurring overage bill shock.",
      "• Holdout Gating: Randomized control proves true uplift [3]."]),
    ("MARGIN-ADJUSTED ROI", "High-Confidence Value Creation",
     [f"• Cost: ${P2['campaign_cost']:,.0f} ($45/sub) | Gross: ${P2['gross_preserved']/1e6:.2f}M ({P2['saved_accounts']:,} saves).",
      f"• 50% Margin Net Lift: +${P2['margin_adj_net']/1e6:.2f}M/yr ({P2['roi_margin_adj']:.2f}x ROI).",
      f"• Break-Even Save Rate: Just {P2['breakeven_save_rate']:.1%} ({P2['payback_months']:.1f}mo payback)."])
]
render_three_card_grid(ax, sol2_cards, header_color=PRIMARY, item_spacing=0.30)
save_slide(pdf, fig, 12)

# SLIDE 13: BUSINESS CASE & SENSITIVITY TABLE
fig, ax = create_base_slide(13, "Financial Case: 50% Margin Basis, Sensitivity & Combined Impact",
                            citation="Sources: Company A Profit Simulation (N=20,000 test scaled to 100k); PoC assumptions: 25% save rate, 50% telecom operating margin.")
draw_card(ax, Rect(0.8, 1.2, 8.2, 6.2))
embed_image(ax, 'figures/fig7_profit_curve.png', Rect(0.9, 1.3, 8.0, 6.0))

draw_card(ax, Rect(9.3, 1.2, 5.9, 6.2))
safe_text(ax, 9.6, 7.0, "MARGIN-ADJUSTED FINANCIAL SUMMARY", fontsize=11, fontweight='bold', color=PRIMARY, va='center')

draw_kpi_badge(ax, Rect(9.6, 5.2, 2.5, 1.5), "Pillar 2 Net (50% Mgn)", f"+${P2['margin_adj_net']/1e6:.2f}M", f"2.22x ROI | BE: {P2['breakeven_save_rate']:.1%}", ACCENT_GREEN)
draw_kpi_badge(ax, Rect(12.4, 5.2, 2.5, 1.5), "P1 ($50 vs $20)", f"-${abs(P1_50['margin_adj_net'])/1e3:.0f}K / +${P1_20['margin_adj_net']/1e3:.0f}K", "Combined: $0.95M / $1.31M", ACCENT_AMBER)

# Sensitivity Matrix Table inside right card
safe_text(ax, 9.6, 4.75, "SAVE-RATE SENSITIVITY (50% CONTRIBUTION MARGIN)", fontsize=8.8, fontweight='bold', color=PRIMARY, va='center')
t_headers = ['Save Rate', 'P2 Gross', 'P2 Net (50%)', 'P1($50) Net', 'P1($20) Net']
t_cols = [9.65, 10.65, 11.75, 12.95, 14.05]
ty = 4.35
draw_card(ax, Rect(9.55, ty - 0.14, 5.4, 0.36), bg='#F1F5F9', border='#CBD5E1')
for th, tx in zip(t_headers, t_cols):
    safe_text(ax, tx, ty + 0.04, th, fontsize=7.3, fontweight='bold', color=TEXT_MAIN, va='center')

for row in SENS:
    ty -= 0.45
    is_base = abs(row['save_rate'] - 0.25) < 0.01
    draw_card(ax, Rect(9.55, ty - 0.14, 5.4, 0.36), bg='#ECFDF5' if is_base else '#FFFFFF', border=CARD_BORDER)
    safe_text(ax, t_cols[0], ty + 0.04, f"{row['save_rate']:.0%}", fontsize=7.6, fontweight='bold' if is_base else 'normal', color=TEXT_MAIN, va='center')
    safe_text(ax, t_cols[1], ty + 0.04, f"${row['p2_gross_m']:.2f}M", fontsize=7.6, color=TEXT_MUTED, va='center')
    safe_text(ax, t_cols[2], ty + 0.04, f"${row['p2_margin_net_m']:+.2f}M", fontsize=7.6, fontweight='bold', color=ACCENT_GREEN if row['p2_margin_net_m'] >= 0 else ACCENT_RED, va='center')
    safe_text(ax, t_cols[3], ty + 0.04, f"${row['p1_50_margin_net_m']:+.2f}M", fontsize=7.6, color=ACCENT_GREEN if row['p1_50_margin_net_m'] >= 0 else ACCENT_RED, va='center')
    safe_text(ax, t_cols[4], ty + 0.04, f"${row['p1_20_margin_net_m']:+.2f}M", fontsize=7.6, color=ACCENT_GREEN if row['p1_20_margin_net_m'] >= 0 else ACCENT_RED, va='center')

draw_card(ax, Rect(9.55, 1.40, 5.4, 0.90), bg='#F8FAFC', border='#E2E8F0', radius=0.08)
safe_text(ax, 9.7, 2.02, "KEY TAKEAWAY FOR CFO", fontsize=8.0, fontweight='bold', color=PRIMARY, va='center')
safe_text(ax, 9.7, 1.68, "Pillar 2 stays profitable down to an 11.2% save rate (+$0.30M at 15%).\nDeploy Pillar 2 first; pilot Pillar 1 ONLY via <=$20 digital credit.", fontsize=7.3, color=TEXT_MUTED, va='center', linespacing=1.2)
save_slide(pdf, fig, 13)

# SLIDE 14: ROADMAP
fig, ax = create_base_slide(14, "Implementation Roadmap: 180-Day Controlled Rollout",
                            citation="Sources: Enterprise CRM deployment design; [3] Ascarza (2018) JMR field experiment holdout protocol.")
phases = [
    ("PHASE 1: DAYS 1–60", "Pilot & Calibration",
     ["• Deploy batch LightGBM scoring on billing telemetry.",
      "• Run 2,000-user randomized pilot on Top 20% VaR.",
      "• Measure real save rate against 11.2% break-even."]),
    ("PHASE 2: DAYS 61–120", "A/B Test & Offer Tuning",
     ["• 50/50 holdout RCT to verify incremental uplift [3].",
      "• Test <=$20 digital credits on Pillar 1 cliff cohort.",
      "• Gate out low-ARPU hardware subsidies."]),
    ("PHASE 3: DAYS 121–180", "Production Scaling",
     ["• Integrate scores directly into agent CRM desktops.",
      "• Monthly retraining to monitor drift and calibration.",
      "• Track realized margin-adjusted ROI weekly."])
]
render_three_card_grid(ax, phases, header_color=PRIMARY, y=2.4, h=5.0, item_spacing=0.30)
draw_card(ax, Rect(0.8, 1.2, 14.4, 1.0), bg='#FFFBEB', border='#FDE68A', radius=0.1)
safe_text(ax, 1.1, 1.85, "RISK MITIGATION & UPLIFT DISCIPLINE", fontsize=9.0, fontweight='bold', color='#92400E', va='center')
safe_text(ax, 1.1, 1.48, "• Holdout Control Group: Mandatory 10% randomized holdout prevents paying incentives to organic stayers ('sleeping dogs').\n• Contact Cap: Max 2 touches per 60-day window across digital and agent channels.", fontsize=8.4, color='#78350F', va='center', linespacing=1.2)
save_slide(pdf, fig, 14)

# SLIDE 15: REFERENCES & DISCLOSURES
fig, ax = create_base_slide(15, "References, Verifiable Sources & AI Methodology Disclosure")
draw_card(ax, Rect(0.8, 1.2, 7.0, 6.2))
safe_text(ax, 1.1, 7.0, "VERIFIABLE LITERATURE & INDUSTRY CITATIONS", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
lit_items = [
    ("[1] Reichheld & Sasser (1990)", "Zero Defections: Quality Comes to Services. Harvard Business Review, 68(5), 105–111."),
    ("[2] Gallo, A. (2014)", "The Value of Keeping the Right Customers. Harvard Business Review (5x–25x CAC vs retention)."),
    ("[3] Ascarza, E. (2018)", "Retention Futility: Targeting High-Risk Customers Might Be Ineffective. J. Marketing Research, 55(1), 80–98."),
    ("[4] Verizon Investor Reports (2024–25)", "Quarterly Operational Metrics (~0.8%–1.1% monthly US postpaid phone churn)."),
    ("[5] Verbeke et al. (2012) & [6] Neslin et al. (2006)", "IEEE TKDE 24(12) comprehensible churn models; JMR 43(2) top-decile lift.")
]
render_titled_bullets(ax, 1.1, 6.45, lit_items, max_chars=48, title_fs=8.8, body_fs=7.6, title_gap=0.20, line_h=0.16, item_gap=0.16)

draw_card(ax, Rect(8.1, 1.2, 7.1, 6.2))
safe_text(ax, 8.4, 7.0, "SOFTWARE LIBRARIES & GENERATIVE AI DISCLOSURE", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
methods = [
    ("Open-Source ML & Data Libraries",
     "[7] LightGBM: Ke et al. (2017) NeurIPS 30. | [8] XGBoost: Chen & Guestrin (2016) KDD.\n[9] Scikit-learn: Pedregosa et al. (2011) JMLR 12. | [10] Pandas: McKinney (2010) SciPy."),
    ("Generative AI Usage Disclosure (Omnicampus Compliance)",
     "Generative AI (Google Gemini / Antigravity IDE Agent) assisted with structuring, refactoring, and slide rendering. All ML training, 5-fold CV, and sensitivity math ran reproducibly in DiwakarVenkat.ipynb.\nRepo: https://github.com/Diva143V/Final-Assignment"),
    ("Submission Package Verification",
     "• Omnicampus Account: DiwakarVenkat\n• Files: DiwakarVenkat.pdf (15 slides) | DiwakarVenkat.ipynb | DiwakarVenkat_references.txt")
]
render_titled_bullets(ax, 8.4, 6.45, methods, max_chars=48, title_fs=8.8, body_fs=7.6, title_gap=0.22, line_h=0.17, item_gap=0.20)
save_slide(pdf, fig, 15)

pdf.close()
print(f"Successfully generated {PDF_PATH} (15 slides)!")
