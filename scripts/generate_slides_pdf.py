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

BG_COLOR = '#FAF9F6'
TEXT_MAIN = '#1C1917'
TEXT_MUTED = '#57534E'
TEXT_LIGHT = '#78716C'
PRIMARY = '#1E3A5F'
SECONDARY = '#3B5B84'
ACCENT_GREEN = '#276749'
ACCENT_RED = '#9B2C2C'
ACCENT_AMBER = '#8C5A1E'
CARD_BG = '#FFFFFF'
CARD_BORDER = '#E5E7EB'

Rect = namedtuple('Rect', ['x', 'y', 'w', 'h'])

BULLET_PREFIX_MAP = {
    '• ': ('• ', 0, '  '),
    '  - ': ('  - ', 2, '    '),
    '- ': ('- ', 0, '  '),
    '* ': ('* ', 0, '  '),
}


def fmt_signed_m(val):
    sign = '+' if val >= 0 else '-'
    return f"{sign}${abs(val):.2f}M"


def wrap_text(text, max_chars):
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


def draw_kpi_badge(ax, rect, title, value, subtitle="", val_color=PRIMARY, bg='#F5F5F4', border=CARD_BORDER):
    draw_card(ax, rect, bg=bg, border=border, lw=0.9, radius=0.08)
    safe_text(ax, rect.x + rect.w / 2, rect.y + rect.h * 0.74, title.upper(), fontsize=8.3, fontweight='bold', color=TEXT_MUTED, ha='center', va='center', zorder=2)
    safe_text(ax, rect.x + rect.w / 2, rect.y + rect.h * 0.44, value, fontsize=17.5, fontweight='bold', color=val_color, ha='center', va='center', zorder=2)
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


def render_three_card_grid(ax, cards, header_color=PRIMARY, y=2.1, h=5.0, item_spacing=0.30):
    for idx, (title, subtitle, points) in enumerate(cards):
        rect = Rect(0.8 + idx * 4.9, y, 4.65, h)
        draw_card(ax, rect, bg=CARD_BG, border=CARD_BORDER, lw=1.0, radius=0.08)
        ax.plot([rect.x + 0.08, rect.x + rect.w - 0.08], [rect.y + rect.h - 0.02, rect.y + rect.h - 0.02], color=header_color, lw=3.0, solid_capstyle='butt', zorder=3)
        safe_text(ax, rect.x + 0.28, rect.y + rect.h - 0.36, title, fontsize=8.8, fontweight='bold', color=header_color, ha='left', va='center')
        safe_text(ax, rect.x + 0.28, rect.y + rect.h - 0.78, subtitle, fontsize=12.0, fontweight='bold', color=TEXT_MAIN, va='center')
        ax.plot([rect.x + 0.28, rect.x + rect.w - 0.28], [rect.y + rect.h - 1.04, rect.y + rect.h - 1.04], color='#E5E7EB', lw=0.8, zorder=2)
        render_bullet_block(ax, rect.x + 0.28, rect.y + rect.h - 1.28, points, max_chars=37, fontsize=9.4, color=TEXT_MUTED, line_spacing=0.24, item_spacing=item_spacing)


def create_base_slide(slide_num, title, citation="", category="GCI WORLD 2026 | FINAL ASSIGNMENT PoC PROPOSAL"):
    fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=DPI, facecolor=BG_COLOR)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    ax.axis('off')
    ax.add_patch(patches.Rectangle((0, 0), 16, 9, facecolor=BG_COLOR, edgecolor='none', zorder=0))

    safe_text(ax, 0.8, 8.45, category.upper(), fontsize=9.2, fontweight='bold', color=SECONDARY, va='center')
    safe_text(ax, 0.8, 8.05, title, fontsize=18.5, fontweight='bold', color=TEXT_MAIN, va='center')
    ax.plot([0.8, 15.2], [7.7, 7.7], color=CARD_BORDER, lw=1.2)

    if citation:
        safe_text(ax, 0.8, 0.85, citation, fontsize=7.8, color=TEXT_MUTED, va='center', style='italic')

    ax.plot([0.8, 15.2], [0.62, 0.62], color=CARD_BORDER, lw=0.8)
    safe_text(ax, 0.8, 0.36, "Company A Telecom Churn PoC", fontsize=8.8, color=TEXT_MUTED, va='center')
    safe_text(ax, 8.0, 0.36, "Prepared for Company A Leadership", fontsize=8.8, color=TEXT_LIGHT, ha='center', va='center')
    safe_text(ax, 15.2, 0.36, f"Slide {slide_num} of 15", fontsize=9.2, fontweight='bold', color=TEXT_MAIN, ha='right', va='center')
    return fig, ax


def save_slide(pdf, fig, _slide_num):
    pdf.savefig(fig, facecolor=fig.get_facecolor())
    plt.close(fig)


print("Building 15 slides...")
pdf = PdfPages(PDF_PATH)
lgb = BENCH['LightGBM (Preferred)']

# SLIDE 1: TITLE
fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=DPI, facecolor='#162238')
ax = fig.add_axes([0, 0, 1, 1])
ax.set_facecolor('#162238')
ax.set_xlim(0, 16)
ax.set_ylim(0, 9)
ax.axis('off')
ax.add_patch(patches.Rectangle((0, 0), 16, 9, facecolor='#162238', edgecolor='none', zorder=0))

ax.plot([1.2, 14.8], [6.25, 6.25], color='#475E82', lw=1.4)
safe_text(ax, 1.2, 6.65, "PROOF OF CONCEPT (PoC) PROPOSAL", fontsize=10.5, fontweight='bold', color='#A3B8D4', va='center')
safe_text(ax, 1.2, 5.15, "Subscriber retention and\nValue-at-Risk targeting for Company A", fontsize=28.5, fontweight='bold', color='#F8FAFC', va='center', linespacing=1.22)
safe_text(ax, 1.2, 3.85, f"Protecting ${P2['gross_preserved']/1e6:.2f}M in annual billing (+${P2['margin_adj_net']/1e6:.2f}M net after 50% margin and campaign cost)", fontsize=13.0, color='#CBD5E1', va='center')

draw_card(ax, Rect(1.2, 1.2, 13.6, 1.7), bg='#1E2E4A', border='#33496B', lw=1.0, radius=0.08)
safe_text(ax, 1.7, 2.35, "AUTHOR", fontsize=8.8, fontweight='bold', color='#A3B8D4', va='center')
safe_text(ax, 1.7, 1.92, "Diwakar Venkat (Omnicampus: DiwakarVenkat)", fontsize=11.5, fontweight='bold', color='#F8FAFC', va='center')
safe_text(ax, 1.7, 1.54, "IT Consulting Associate | Final Assignment", fontsize=10, color='#CBD5E1', va='center')
safe_text(ax, 9.6, 2.35, "SCOPE", fontsize=8.8, fontweight='bold', color='#A3B8D4', va='center')
safe_text(ax, 9.6, 1.92, "Client: Company A (Wireless Operator)", fontsize=11.0, fontweight='bold', color='#F8FAFC', va='center')
safe_text(ax, 9.6, 1.54, f"{DS['total_customers']:,} subscribers (31–60 day churn window)", fontsize=10, color='#CBD5E1', va='center')
save_slide(pdf, fig, 1)

# SLIDE 2: EXECUTIVE SUMMARY
fig, ax = create_base_slide(2, "Executive summary: target high-revenue churners first",
                            citation="Sources: Company A dataset (N=100,000); [1] Reichheld & Sasser (1990); [3] Ascarza (2018); [6] Ke et al. (2017).")
pillars = [
    ("1. PROBLEM", "High churn in 31–60d window",
     [f"• {DS['overall_churn_rate']:.1%} churn leaves ${DS['churned_monthly_rev']/1e6:.2f}M/mo at risk.",
      "• No churn scoring today.",
      "• Blanket offers waste money on $15/mo accounts."],
     ACCENT_RED),
    ("2. EVIDENCE", "What precedes defection",
     ["• Churn rises from 37.6% to 55.1% past Month 9.",
      "• Churners cut usage by -22.8% before leaving.",
      f"• LightGBM reaches {lgb['ROC_AUC']:.3f} AUC ({CV['lgbm_cv_mean_auc']:.3f} CV)."],
     PRIMARY),
    ("3. PLAN", "Two distinct interventions",
     ["• Pillar 2: Spend $45/sub on top 20% Value-at-Risk.",
      "• Pillar 1: $50 vouchers lose -$155K on 50% margin.",
      "• Limit Pillar 1 to ≤$20 digital credits."],
     SECONDARY),
    ("4. IMPACT", "50% margin economics",
     [f"• Pillar 2 adds +${P2['margin_adj_net']/1e6:.2f}M/yr net ({P2['roi_margin_adj']:.2f}x ROI).",
      f"• Preserves ${P2['gross_preserved']/1e6:.2f}M in annual billing.",
      f"• Breaks even at an {P2['breakeven_save_rate']:.1%} save rate."],
     ACCENT_GREEN)
]
for idx, (tag, heading, bullets, accent_col) in enumerate(pillars):
    rect = Rect(0.8 + idx * 3.65, 3.05, 3.45, 4.30)
    draw_card(ax, rect, bg=CARD_BG, border=CARD_BORDER, lw=1.0, radius=0.08)
    ax.plot([rect.x + 0.06, rect.x + rect.w - 0.06], [rect.y + rect.h - 0.02, rect.y + rect.h - 0.02], color=accent_col, lw=3.0, solid_capstyle='butt', zorder=3)
    safe_text(ax, rect.x + 0.24, rect.y + rect.h - 0.34, tag, fontsize=8.8, fontweight='bold', color=accent_col, ha='left', va='center')
    safe_text(ax, rect.x + 0.24, rect.y + rect.h - 0.72, heading, fontsize=11.0, fontweight='bold', color=TEXT_MAIN, va='center')
    ax.plot([rect.x + 0.24, rect.x + rect.w - 0.24], [rect.y + rect.h - 0.96, rect.y + rect.h - 0.96], color='#E5E7EB', lw=0.8, zorder=2)
    render_bullet_block(ax, rect.x + 0.24, rect.y + rect.h - 1.18, bullets, max_chars=29, fontsize=9.2, color=TEXT_MUTED, line_spacing=0.24, item_spacing=0.26)

draw_card(ax, Rect(0.8, 1.35, 14.4, 1.35), bg='#F5F5F4', border=CARD_BORDER, radius=0.08)
ax.plot([0.82, 0.82], [1.43, 2.62], color=PRIMARY, lw=3.5, zorder=3)
safe_text(ax, 1.15, 2.25, "DECISION NEEDED", fontsize=9.2, fontweight='bold', color=PRIMARY, va='center')
safe_text(ax, 1.15, 1.78, "Approve a 2,000-account Pillar 2 pilot to verify the 11.2% break-even save rate before scaling to 20,000 accounts [3].", fontsize=9.6, color=TEXT_MAIN, va='center')
save_slide(pdf, fig, 2)

# SLIDE 3: MARKET ANALYSIS
fig, ax = create_base_slide(3, "Industry retention economics and holdout risks",
                            citation="Sources: [1] Reichheld & Sasser (1990) HBR; [2] Gallo (2014) HBR; [3] Ascarza (2018) JMR.")
draw_card(ax, Rect(0.8, 1.2, 7.0, 6.2))
safe_text(ax, 1.2, 7.0, "WHY RETENTION SPEND NEEDS GUARDRAILS", fontsize=12, fontweight='bold', color=PRIMARY, va='center')
trends = [
    ("Acquisition costs 5x to 25x more than retention",
     "Replacing defectors burns acquisition capital that takes months of recurring billing to recover [2]."),
    ("A 5-point drop in defection lifts profit 25% to 85%",
     "Longer tenure spreads fixed service overhead and lowers support costs per account [1]."),
    ("Risk-only targeting can waste budget",
     "Field experiments show targeting high-risk accounts without holdout controls often funds subscribers who would leave anyway or never intended to leave [3].")
]
render_titled_bullets(ax, 1.2, 6.35, trends, max_chars=49, title_fs=10.5, body_fs=9.2, title_gap=0.28, line_h=0.22, item_gap=0.38)

draw_card(ax, Rect(8.1, 1.2, 7.1, 6.2))
safe_text(ax, 8.4, 7.0, "PUBLISHED BENCHMARKS & PoC ASSUMPTIONS", fontsize=12, fontweight='bold', color=PRIMARY, va='center')
draw_kpi_badge(ax, Rect(8.4, 4.9, 3.1, 1.7), "Company A Sample", "49.56%", "31–60d Window Churn", val_color=ACCENT_RED)
draw_kpi_badge(ax, Rect(11.8, 4.9, 3.1, 1.7), "Acquisition Multiplier", "5x - 25x", "Cost vs Retention (HBR [2])", val_color=PRIMARY)
draw_kpi_badge(ax, Rect(8.4, 2.9, 3.1, 1.7), "5% Retention Lift", "+25% - 85%", "Profit Impact (HBR [1])", val_color=ACCENT_GREEN)
draw_kpi_badge(ax, Rect(11.8, 2.9, 3.1, 1.7), "Uplift Validation", "Holdout RCT", "Required by Ascarza (2018) [3]", val_color=SECONDARY)
draw_card(ax, Rect(8.4, 1.4, 6.5, 1.25), bg='#F5F5F4', border=CARD_BORDER, radius=0.08)
safe_text(ax, 8.6, 2.35, "PLANNING ASSUMPTIONS (NOT CITED BENCHMARKS)", fontsize=8.5, fontweight='bold', color=TEXT_MAIN, va='center')
safe_text(ax, 8.6, 1.95, "Campaign costs ($45 / $50 / $20), the 25% save rate, and the 50% margin are internal\nplanning assumptions tested across 10%–35% save rates on Slide 13.", fontsize=7.8, color=TEXT_MUTED, va='top', linespacing=1.25)
save_slide(pdf, fig, 3)

# SLIDE 4: CURRENT STATE
fig, ax = create_base_slide(4, "Company A loses $2.87M a month in billing from churn",
                            citation="Source: Company A Client.csv and Record.csv (N=100,000).")
draw_kpi_badge(ax, Rect(0.8, 5.7, 3.3, 1.7), "Subscribers", f"{DS['total_customers']:,}", "Joined Client + Record", PRIMARY)
draw_kpi_badge(ax, Rect(4.4, 5.7, 3.3, 1.7), "Monthly Billing", f"${DS['total_monthly_rev']/1e6:.2f}M", f"${DS['annualized_rev_run_rate']/1e6:.2f}M annualized run-rate", PRIMARY)
draw_kpi_badge(ax, Rect(8.0, 5.7, 3.3, 1.7), "31–60d Churn Share", f"{DS['overall_churn_rate']:.2%}", "Evaluation snapshot", ACCENT_RED)
draw_kpi_badge(ax, Rect(11.6, 5.7, 3.6, 1.7), "Churned Billing", f"${DS['churned_monthly_rev']/1e6:.2f}M/mo", f"${DS['churned_rev_run_rate']/1e6:.2f}M annualized run-rate", ACCENT_RED)

draw_card(ax, Rect(0.8, 1.2, 6.9, 4.2))
safe_text(ax, 1.1, 5.05, "WHAT THE BASELINE SHOWS", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
bullets_s4 = [
    "• 49.56% is the share churning in the 31–60 day window, not a 4.1%/mo steady rate.",
    f"• Leaving accounts bill ${DS['churned_monthly_rev']/1e6:.2f}M/month (${DS['churned_rev_run_rate']/1e6:.2f}M annualized run-rate if unreplaced).",
    "• Spending $45 evenly across all accounts destroys margin on low-ARPU plans."
]
render_bullet_block(ax, 1.1, 4.55, bullets_s4, max_chars=42, fontsize=9.0, color=TEXT_MUTED, line_spacing=0.22, item_spacing=0.24)

draw_card(ax, Rect(8.0, 1.2, 7.2, 4.2))
safe_text(ax, 8.3, 5.05, "MONTHLY BILLING SPLIT ($ MILLIONS / MO)", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
ax_sub = fig.add_axes([0.56, 0.18, 0.37, 0.31])
vals_rev = [(DS['total_monthly_rev'] - DS['churned_monthly_rev'])/1e6, DS['churned_monthly_rev']/1e6]
ax_sub.barh(['Retained\n($2.98M/mo)', 'Churned\n($2.87M/mo)'], vals_rev, color=[PRIMARY, ACCENT_RED], height=0.45)
ax_sub.set_xlim(0, 4.4)
for idx, val in enumerate(vals_rev):
    ax_sub.text(val + 0.08, idx, f"${val:.2f}M/mo ({val/(DS['total_monthly_rev']/1e6)*100:.1f}%)", va='center', fontweight='bold', fontsize=10)
ax_sub.set_xlabel('Monthly Billing ($ Millions)', fontsize=10, fontweight='bold')
ax_sub.spines['top'].set_visible(False)
ax_sub.spines['right'].set_visible(False)
save_slide(pdf, fig, 4)

# SLIDE 5: EDA 1
fig, ax = create_base_slide(5, "Churn rises past Month 9 and stays near 55–59%",
                            citation="Source: Company A Record.csv and Client.csv (N=100,000; 300–420d window = 23,807 subs at 58.46% churn).")
draw_card(ax, Rect(0.8, 1.2, 8.8, 6.2))
embed_image(ax, 'figures/fig2_equipment_cliff.png', Rect(0.9, 1.3, 8.6, 6.0))
draw_card(ax, Rect(9.9, 1.2, 5.3, 6.2))
safe_text(ax, 10.2, 7.0, "CHURN BY HANDSET AGE (eqpdays)", fontsize=11.5, fontweight='bold', color=PRIMARY, va='center')
insights_s5 = [
    ("Sharp jump past Month 9", "Churn moves from 37.6% at 6–9 months to 55.1% at 9–12 months, and reaches 58.5% in days 300–420 (23,807 accounts)."),
    ("Risk stays high past 26 months", "Churn stays above 53% after year one and peaks at 59.3% for handsets aged 26+ months."),
    ("Why $50 vouchers still fail here", "Aging-window users outside Pillar 2 average $37.90/mo ARPU, too thin to pay back a $50 subsidy.")
]
render_titled_bullets(ax, 10.2, 6.35, insights_s5, max_chars=34, title_fs=10.0, body_fs=9.0, title_gap=0.25, line_h=0.21, item_gap=0.35)
save_slide(pdf, fig, 5)

# SLIDE 6: EDA 2
fig, ax = create_base_slide(6, "Churners cut calling minutes 22.8% before leaving",
                            citation="Source: Company A Record.csv (N=100,000; change_mou = % change in MOU vs. prior 3-month average).")
draw_card(ax, Rect(0.8, 1.2, 8.8, 6.2))
embed_image(ax, 'figures/fig3_usage_decay.png', Rect(0.9, 1.3, 8.6, 6.0))
draw_card(ax, Rect(9.9, 1.2, 5.3, 6.2))
safe_text(ax, 10.2, 7.0, "EARLY USAGE DROP (change_mou)", fontsize=11.5, fontweight='bold', color=PRIMARY, va='center')
insights_s6 = [
    ("-22.8% mean usage drop", "Accounts that churn cut monthly minutes by 22.8% on average vs. -5.3% for stayers."),
    ("Gradual exit before disconnect", "Subscribers shift calls to another line or Wi-Fi weeks before they cancel."),
    ("CRM trigger rule", "Accounts with change_mou below -20% get flagged for outreach 30–60 days before exit.")
]
render_titled_bullets(ax, 10.2, 6.35, insights_s6, max_chars=34, title_fs=10.0, body_fs=9.0, title_gap=0.25, line_h=0.21, item_gap=0.35)
save_slide(pdf, fig, 6)

# SLIDE 7: EDA 3
fig, ax = create_base_slide(7, "Top 20% of accounts carry 42.3% of monthly billing",
                            citation="Sources: Company A Record.csv; [5] Neslin et al. (2006) JMR value-based churn targeting.")
draw_card(ax, Rect(0.8, 1.2, 8.8, 6.2))
embed_image(ax, 'figures/fig1_revenue_deciles.png', Rect(0.9, 1.3, 8.6, 6.0))
draw_card(ax, Rect(9.9, 1.2, 5.3, 6.2))
safe_text(ax, 10.2, 7.0, "WHY WE RANK BY P(CHURN) x ARPU", fontsize=11.5, fontweight='bold', color=PRIMARY, va='center')
insights_s7 = [
    ("10x spread in monthly billing", "Decile 10 averages $157.87/mo against Decile 1 at $15.23/mo."),
    ("Churn is flat across deciles", "Top-decile accounts leave at 49.2%, nearly identical to the 49.56% base rate."),
    ("Value-at-Risk adds +9.1 pp lift", "Ranking by P(Churn) x ARPU lifts target-cohort churn from 48.4% (ARPU alone) to 57.5% at $115.97 ARPU [5].")
]
render_titled_bullets(ax, 10.2, 6.35, insights_s7, max_chars=36, title_fs=10.0, body_fs=9.0, title_gap=0.25, line_h=0.21, item_gap=0.35)
save_slide(pdf, fig, 7)

# SLIDE 8: ML ARCHITECTURE
fig, ax = create_base_slide(8, "How we split the data and built 117 features",
                            citation="Sources: [5] Neslin et al. (2006); [6] Ke et al. (2017); [8] Pedregosa et al. (2011).")
steps_s8 = [
    ("1. SPLIT FIRST", "Zero test leakage",
     ["• Split 80,000 train / 20,000 test before touching features.",
      "• Fit medians, categories, and scalers on train only [8].",
      "• Keep var_score out of model inputs; compute post-scoring."]),
    ("2. FEATURES", f"{DS['n_features_engineered']} inputs total",
     ["• Added 19 ratios for usage drops, overage spikes, and call failures.",
      "• rev_per_mou (#3) and base_charge_ratio (#7) ranked in top 10.",
      "• No post-churn fields included."]),
    ("3. VALIDATION", "5-fold CV + hold-out",
     ["• 5-fold Stratified CV on train gave 0.6975 ± 0.0048 AUC.",
      "• Held-out 20,000 accounts used to compare four models.",
      "• Scored on ROC-AUC and PR-AUC for rank ordering [5]."])
]
render_three_card_grid(ax, steps_s8, header_color=PRIMARY, y=2.65, h=4.65, item_spacing=0.30)
draw_card(ax, Rect(0.8, 1.30, 14.4, 1.05), bg='#F5F5F4', border=CARD_BORDER, radius=0.08)
ax.plot([0.82, 0.82], [1.38, 2.27], color=PRIMARY, lw=3.2, zorder=3)
safe_text(ax, 1.15, 2.02, "PIPELINE GUARANTEE", fontsize=8.8, fontweight='bold', color=PRIMARY, va='center')
safe_text(ax, 1.15, 1.62, "All feature ratios, imputations, and LightGBM CV folds execute strictly inside training data before any hold-out scoring.", fontsize=9.2, color=TEXT_MAIN, va='center')
save_slide(pdf, fig, 8)

# SLIDE 9: BENCHMARK
fig, ax = create_base_slide(9, "LightGBM and XGBoost match on AUC (0.6968 vs 0.6953)",
                            citation="Sources: Single 80/20 hold-out split (N=20,000) + 5-fold CV; [6] Ke et al. (2017); [7] Chen & Guestrin (2016); [8] Pedregosa et al. (2011).")
draw_card(ax, Rect(0.8, 1.2, 7.8, 6.2))
safe_text(ax, 1.1, 7.0, "HOLD-OUT TEST RESULTS (N=20,000)", fontsize=11, fontweight='bold', color=PRIMARY, va='center')

headers = ['Model', 'Accuracy', 'ROC-AUC', 'F1-Score', 'Recall']
col_x = [1.1, 4.0, 5.1, 6.2, 7.3]
y_t = 6.4
draw_card(ax, Rect(1.0, y_t - 0.15, 7.4, 0.48), bg='#F5F5F4', border='#D6D3D1', radius=0.06)
for h_text, cx in zip(headers, col_x):
    safe_text(ax, cx, y_t + 0.08, h_text, fontsize=9.0, fontweight='bold', color=TEXT_MAIN, va='center')

bench_rows = [
    ("Logistic Regression (Baseline)", '#FFFFFF', False),
    ("Random Forest Classifier", '#FFFFFF', False),
    ("XGBoost (Regularized)", '#FFFFFF', False),
    ("LightGBM (Preferred)", '#F5F5F4', True),
]
for model_name, bg_r, highlight in bench_rows:
    m = BENCH[model_name]
    y_t -= 0.62
    draw_card(ax, Rect(1.0, y_t - 0.14, 7.4, 0.48), bg=bg_r, border=PRIMARY if highlight else CARD_BORDER, lw=1.2 if highlight else 0.9, radius=0.06)
    safe_text(ax, col_x[0], y_t + 0.10, model_name, fontsize=9.0, fontweight='bold' if highlight else 'normal', color=PRIMARY if highlight else TEXT_MAIN, va='center')
    safe_text(ax, col_x[1], y_t + 0.10, f"{m['Accuracy']:.2%}", fontsize=9.0, color=TEXT_MUTED, va='center')
    safe_text(ax, col_x[2], y_t + 0.10, f"{m['ROC_AUC']:.4f}", fontsize=9.0, fontweight='bold', color=ACCENT_GREEN if highlight else TEXT_MUTED, va='center')
    safe_text(ax, col_x[3], y_t + 0.10, f"{m['F1_Score']:.4f}", fontsize=9.0, color=TEXT_MUTED, va='center')
    safe_text(ax, col_x[4], y_t + 0.10, f"{m['Recall']:.2%}", fontsize=9.0, color=TEXT_MUTED, va='center')

draw_card(ax, Rect(1.0, 1.40, 7.4, 2.25), bg='#F5F5F4', border=CARD_BORDER, radius=0.08)
safe_text(ax, 1.2, 3.35, "WHY WE PICKED LIGHTGBM", fontsize=9.5, fontweight='bold', color=PRIMARY, va='center')
champ_bullets = [
    f"• Tied with XGBoost on AUC ({lgb['ROC_AUC']:.4f} vs {BENCH['XGBoost (Regularized)']['ROC_AUC']:.4f}, inside ±{CV['lgbm_cv_std_auc']:.4f} CV noise).",
    f"• 5-fold CV on train: {CV['lgbm_cv_mean_auc']:.4f} ± {CV['lgbm_cv_std_auc']:.4f} AUC ({lgb['PR_AUC']:.4f} PR-AUC).",
    "• Preferred because it trains and scores batch accounts faster [6]."
]
render_bullet_block(ax, 1.2, 2.98, champ_bullets, max_chars=56, fontsize=8.4, color=TEXT_MUTED, line_spacing=0.20, item_spacing=0.18)

draw_card(ax, Rect(8.9, 1.2, 6.3, 6.2))
embed_image(ax, 'figures/fig4_model_evaluation.png', Rect(9.0, 1.3, 6.1, 6.0))
save_slide(pdf, fig, 9)

# SLIDE 10: EXPLAINABILITY
fig, ax = create_base_slide(10, "What predicts churn in LightGBM",
                            citation="Sources: LightGBM split counts; [4] Verbeke et al. (2012) IEEE TKDE.")
draw_card(ax, Rect(0.8, 1.2, 8.8, 6.2))
embed_image(ax, 'figures/fig5_feature_importance.png', Rect(0.9, 1.3, 8.6, 6.0))
draw_card(ax, Rect(9.9, 1.2, 5.3, 6.2))
safe_text(ax, 10.2, 7.0, "TOP SIGNALS AND ACTIONS", fontsize=11.5, fontweight='bold', color=PRIMARY, va='center')
drivers = [
    ("Usage and bill shifts (#1, #2)", "change_mou and change_rev spot accounts cutting usage 30–60 days before exit."),
    ("Price per minute (#3, #7)", "rev_per_mou and base_charge_ratio flag overpaying or overage-hit plans."),
    ("Handset age and tenure (#8, #5)", "eqpdays and months capture higher churn past Month 9."),
    ("Handset price and credit (#12, #11)", "hnd_price and crclscod gate who qualifies for retention spend [4].")
]
render_titled_bullets(ax, 10.2, 6.35, drivers, max_chars=34, title_fs=9.8, body_fs=8.8, title_gap=0.24, line_h=0.20, item_gap=0.28)
save_slide(pdf, fig, 10)

# SLIDE 11: STRATEGIC PILLAR 1
fig, ax = create_base_slide(11, "Why a $50 hardware voucher loses $155K on aging accounts",
                            citation="Sources: Company A non-overlapping 300–420d cohort (P≥0.50); PoC assumptions: 25% save rate, 50% margin.")
sol1_cards = [
    ("1. COHORT", "12,295 aging accounts",
     [f"• Accounts in days 300–420 outside Pillar 2, gated at P ≥ 0.50.",
      f"• Churn is high ({P1_50['target_churn']:.1%}), but ARPU is only ${P1_50['target_arpu']:.2f}/mo.",
      f"• {P1_50['expected_churners']:,} expected churners."]),
    ("2. $50 VOUCHER FAILS", "-$155,443 at 50% margin",
     [f"• Costs ${P1_50['campaign_cost']:,.0f} upfront ($50 per account).",
      f"• Saves {P1_50['saved_accounts']:,} accounts (${P1_50['gross_preserved']:,.0f} gross billing).",
      f"• Margin contribution is ${P1_50['gross_preserved']*0.5:,.0f}, losing ${abs(P1_50['margin_adj_net']):,.0f} (needs {P1_50['breakeven_save_rate']:.1%})."]),
    ("3. $20 DIGITAL CREDIT", "+$213,407 if save rate holds",
     [f"• Cutting offer cost to $20 drops spend to ${P1_20['campaign_cost']:,.0f}.",
      f"• At 25% save rate: +${P1_20['margin_adj_net']:,.0f} net ({P1_20['roi_margin_adj']:.2f}x ROI).",
      f"• Break-even drops to {P1_20['breakeven_save_rate']:.1%}."])
]
render_three_card_grid(ax, sol1_cards, header_color=ACCENT_AMBER, y=2.65, h=4.65, item_spacing=0.22)
draw_card(ax, Rect(0.8, 1.25, 14.4, 1.15), bg='#F5F5F4', border=CARD_BORDER, radius=0.08)
ax.plot([0.82, 0.82], [1.33, 2.32], color=ACCENT_AMBER, lw=3.5, zorder=3)
safe_text(ax, 1.15, 2.02, "ASSUMPTION CAVEAT", fontsize=9.2, fontweight='bold', color=ACCENT_AMBER, va='center')
safe_text(ax, 1.15, 1.62, "+$213,407 assumes a $20 credit saves 25% just like a $50 voucher. At a 15% save rate, margin-adjusted net drops to +$0.03M (Slide 13).", fontsize=9.2, color=TEXT_MAIN, va='center')
save_slide(pdf, fig, 11)

# SLIDE 12: STRATEGIC PILLAR 2
fig, ax = create_base_slide(12, "Spending $45 per account on the top 20% Value-at-Risk",
                            citation="Sources: Company A Top 20% VaR simulation; [3] Ascarza (2018) JMR; [5] Neslin et al. (2006) JMR.")
sol2_cards = [
    ("1. TARGET COHORT", "20,000 high-value users",
     ["• Top 20% ranked by P(Churn) x ARPU [5].",
      f"• Mean ARPU is ${P2['target_arpu']:.2f}/mo with {P2['target_churn']:.1%} churn.",
      "• Model adds +9.1 pp churn over ARPU sorting."]),
    ("2. OUTREACH PLAN", "Care calls and plan fixes",
     ["• Trigger when change_mou < -20% or account ranks in top 20% VaR.",
      "• Right-size plans for accounts hit by overage fees.",
      "• Hold out 10% randomly to measure true lift [3]."]),
    ("3. MARGIN-ADJ RETURN", "+$1.10M net at 50% margin",
     [f"• We spend ${P2['campaign_cost']:,.0f} ($45 per account).",
      f"• 25% save rate keeps {P2['saved_accounts']:,} users (${P2['gross_preserved']/1e6:.2f}M gross).",
      f"• Net gain is +${P2['margin_adj_net']/1e6:.2f}M ({P2['roi_margin_adj']:.2f}x ROI; {P2['breakeven_save_rate']:.1%} break-even)."])
]
render_three_card_grid(ax, sol2_cards, header_color=PRIMARY, y=2.65, h=4.65, item_spacing=0.28)
draw_card(ax, Rect(0.8, 1.25, 14.4, 1.15), bg='#F5F5F4', border=CARD_BORDER, radius=0.08)
ax.plot([0.82, 0.82], [1.33, 2.32], color=ACCENT_GREEN, lw=3.5, zorder=3)
safe_text(ax, 1.15, 2.02, "OPERATIONAL PRIORITY", fontsize=9.2, fontweight='bold', color=ACCENT_GREEN, va='center')
safe_text(ax, 1.15, 1.62, "Pillar 2 captures 84% of combined margin-adjusted upside ($1.10M) while staying net-positive even if save rates halve to 12%.", fontsize=9.2, color=TEXT_MAIN, va='center')
save_slide(pdf, fig, 12)

# SLIDE 13: BUSINESS CASE & SENSITIVITY TABLE
fig, ax = create_base_slide(13, "Pillar 2 returns +$1.10M at 50% margin and breaks even at an 11.2% save rate",
                            citation="Sources: Company A simulation (N=20,000 scaled to 100,000); planning assumptions: 25% save rate, 50% margin.")
draw_card(ax, Rect(0.8, 1.2, 8.2, 6.2))
embed_image(ax, 'figures/fig7_profit_curve.png', Rect(0.9, 1.3, 8.0, 6.0))

draw_card(ax, Rect(9.3, 1.2, 5.9, 6.2))
safe_text(ax, 9.6, 7.0, "50% MARGIN ECONOMICS & SENSITIVITY", fontsize=11, fontweight='bold', color=PRIMARY, va='center')

draw_kpi_badge(ax, Rect(9.6, 5.2, 2.5, 1.5), "Pillar 2 Net (50% Mgn)", f"+${P2['margin_adj_net']/1e6:.2f}M", f"2.22x ROI | BE: {P2['breakeven_save_rate']:.1%}", ACCENT_GREEN)
draw_kpi_badge(ax, Rect(12.4, 5.2, 2.5, 1.5), "P1 ($50 vs $20)", f"-${abs(P1_50['margin_adj_net'])/1e3:.0f}K / +${P1_20['margin_adj_net']/1e3:.0f}K", "Combined: $0.95M / $1.31M", ACCENT_AMBER)

safe_text(ax, 9.6, 4.75, "SAVE-RATE SENSITIVITY (50% MARGIN)", fontsize=8.8, fontweight='bold', color=PRIMARY, va='center')
t_headers = ['Save Rate', 'P2 Gross', 'P2 Net (50%)', 'P1($50) Net', 'P1($20) Net']
t_cols = [9.65, 10.65, 11.75, 12.95, 14.05]
ty = 4.35
draw_card(ax, Rect(9.55, ty - 0.14, 5.4, 0.36), bg='#F5F5F4', border='#D6D3D1', radius=0.05)
for th, tx in zip(t_headers, t_cols):
    safe_text(ax, tx, ty + 0.04, th, fontsize=7.3, fontweight='bold', color=TEXT_MAIN, va='center')

for row in SENS:
    ty -= 0.45
    is_base = abs(row['save_rate'] - 0.25) < 0.01
    draw_card(ax, Rect(9.55, ty - 0.14, 5.4, 0.36), bg='#F5F5F4' if is_base else '#FFFFFF', border=PRIMARY if is_base else CARD_BORDER, lw=1.0 if is_base else 0.7, radius=0.05)
    safe_text(ax, t_cols[0], ty + 0.04, f"{row['save_rate']:.0%}", fontsize=7.6, fontweight='bold' if is_base else 'normal', color=TEXT_MAIN, va='center')
    safe_text(ax, t_cols[1], ty + 0.04, f"${row['p2_gross_m']:.2f}M", fontsize=7.6, color=TEXT_MUTED, va='center')
    safe_text(ax, t_cols[2], ty + 0.04, fmt_signed_m(row['p2_margin_net_m']), fontsize=7.6, fontweight='bold', color=ACCENT_GREEN if row['p2_margin_net_m'] >= 0 else ACCENT_RED, va='center')
    safe_text(ax, t_cols[3], ty + 0.04, fmt_signed_m(row['p1_50_margin_net_m']), fontsize=7.6, color=ACCENT_GREEN if row['p1_50_margin_net_m'] >= 0 else ACCENT_RED, va='center')
    safe_text(ax, t_cols[4], ty + 0.04, fmt_signed_m(row['p1_20_margin_net_m']), fontsize=7.6, color=ACCENT_GREEN if row['p1_20_margin_net_m'] >= 0 else ACCENT_RED, va='center')

draw_card(ax, Rect(9.55, 1.40, 5.4, 0.90), bg='#F5F5F4', border=CARD_BORDER, radius=0.06)
safe_text(ax, 9.7, 2.02, "BOTTOM LINE", fontsize=8.0, fontweight='bold', color=PRIMARY, va='center')
safe_text(ax, 9.7, 1.68, "Pillar 2 pays back in 5.4 months and stays positive down to 11.2% (+$0.30M at 15%).\nOnly pilot Pillar 1 if delivered as a ≤$20 digital credit.", fontsize=7.3, color=TEXT_MUTED, va='center', linespacing=1.2)
save_slide(pdf, fig, 13)

# SLIDE 14: ROADMAP
fig, ax = create_base_slide(14, "180-day rollout with a 10% holdout control group",
                            citation="Source: [3] Ascarza (2018) JMR holdout experiment design.")
phases = [
    ("DAYS 1–60", "2,000-account pilot",
     ["• Score billing files weekly with LightGBM.",
      "• Contact 2,000 Top 20% VaR accounts.",
      "• Compare save rate to the 11.2% break-even."]),
    ("DAYS 61–120", "Holdout RCT and offer test",
     ["• Split treatment vs control 50/50 [3].",
      "• Test ≤$20 digital credits on aging accounts.",
      "• Block $50 subsidies on low-ARPU plans."]),
    ("DAYS 121–180", "CRM rollout",
     ["• Push risk flags into retention agent queues.",
      "• Retrain monthly to catch drift.",
      "• Report net margin lift weekly."])
]
render_three_card_grid(ax, phases, header_color=PRIMARY, y=2.65, h=4.65, item_spacing=0.30)
draw_card(ax, Rect(0.8, 1.25, 14.4, 1.15), bg='#F5F5F4', border=CARD_BORDER, radius=0.08)
ax.plot([0.82, 0.82], [1.33, 2.32], color=ACCENT_AMBER, lw=3.5, zorder=3)
safe_text(ax, 1.15, 1.98, "CONTROLS", fontsize=9.2, fontweight='bold', color=ACCENT_AMBER, va='center')
safe_text(ax, 1.15, 1.56, "• Keep a 10% untreated holdout group to verify we do not pay incentives to accounts that would stay anyway.\n• Cap outreach at 2 messages per 60-day window.", fontsize=8.8, color=TEXT_MAIN, va='center', linespacing=1.25)
save_slide(pdf, fig, 14)

# SLIDE 15: REFERENCES & DISCLOSURES
fig, ax = create_base_slide(15, "References and AI disclosure")
draw_card(ax, Rect(0.8, 1.2, 7.0, 6.2), radius=0.08)
safe_text(ax, 1.1, 7.0, "REFERENCES (1/2)", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
lit_items = [
    ("[1] Reichheld, F. F., & Sasser, W. E., Jr. (1990)", "Zero Defections: Quality Comes to Services. Harvard Business Review, 68(5), 105-111."),
    ("[2] Gallo, A. (2014)", "The Value of Keeping the Right Customers. Harvard Business Review."),
    ("[3] Ascarza, E. (2018)", "Retention Futility: Targeting High-Risk Customers Might Be Ineffective. J. Marketing Research, 55(1), 80-98."),
    ("[4] Verbeke, W., et al. (2012)", "Building comprehensible customer churn prediction models. IEEE TKDE, 24(12), 2192-2204."),
    ("[5] Neslin, S. A., et al. (2006)", "Defection Detection: Measuring Predictive Accuracy of Churn Models. JMR, 43(2), 204-211.")
]
render_titled_bullets(ax, 1.1, 6.45, lit_items, max_chars=52, title_fs=8.8, body_fs=7.6, title_gap=0.20, line_h=0.16, item_gap=0.16)

draw_card(ax, Rect(8.1, 1.2, 7.1, 6.2), radius=0.08)
safe_text(ax, 8.4, 7.0, "SOFTWARE REFERENCES (2/2) & AI DISCLOSURE", fontsize=11, fontweight='bold', color=PRIMARY, va='center')
methods = [
    ("Libraries",
     "[6] Ke, G., et al. (2017) LightGBM, NeurIPS 30, 3146-3154.\n[7] Chen, T., & Guestrin, C. (2016) XGBoost, ACM SIGKDD, 785-794.\n[8] Pedregosa, F., et al. (2011) Scikit-learn, JMLR 12, 2825-2830.\n[9] McKinney, W. (2010) Pandas, SciPy 2010, 56-61."),
    ("Generative AI disclosure",
     "Google Gemini (Antigravity IDE agent) assisted with Python edits and slide layout. All models, 5-fold CV, and financial checks ran on Client.csv and Record.csv in DiwakarVenkat.ipynb.\nRepo: https://github.com/Diva143V/Final-Assignment"),
    ("Submitted files",
     "Omnicampus account: DiwakarVenkat\nFiles: DiwakarVenkat.pdf | DiwakarVenkat.ipynb | DiwakarVenkat_references.txt")
]
render_titled_bullets(ax, 8.4, 6.45, methods, max_chars=56, title_fs=8.8, body_fs=7.6, title_gap=0.22, line_h=0.17, item_gap=0.18)
save_slide(pdf, fig, 15)

pdf.close()
print(f"Successfully generated {PDF_PATH} (15 slides)!")
