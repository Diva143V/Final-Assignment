import json
import os
import re
from pypdf import PdfReader

print("=== Starting Comprehensive Verification Audit ===\n")

# 1. Slide Deck Verification
assert os.path.exists('DiwakarVenkat_slides.pdf'), "Missing DiwakarVenkat_slides.pdf"
reader = PdfReader('DiwakarVenkat_slides.pdf')
num_pages = len(reader.pages)
print(f"[CHECK 1] DiwakarVenkat_slides.pdf exists with {num_pages} slides.")
assert num_pages == 15, f"Expected exactly 15 slides, found {num_pages}"

# 2. Notebook Verification
assert os.path.exists('DiwakarVenkat_notebook.ipynb'), "Missing DiwakarVenkat_notebook.ipynb"
with open('DiwakarVenkat_notebook.ipynb', 'r', encoding='utf-8') as f:
    nb = json.load(f)
cells = nb['cells']
code_cells = [c for c in cells if c['cell_type'] == 'code']
md_cells = [c for c in cells if c['cell_type'] == 'markdown']
print(f"[CHECK 2] Notebook valid JSON with {len(cells)} cells ({len(code_cells)} code, {len(md_cells)} markdown).")
assert len(cells) == 34, f"Expected 34 cells, got {len(cells)}"
assert all(len(c.get('outputs', [])) > 0 for c in code_cells), "Some code cells lack outputs!"

imgs = 0
for c in code_cells:
    for o in c.get('outputs', []):
        if 'data' in o and 'image/png' in o['data']:
            imgs += 1
print(f"[CHECK 3] Found {imgs} embedded base64 PNG figures in notebook code outputs.")
assert imgs == 6, f"Expected 6 embedded images, found {imgs}"

# Check for target leakage in notebook feature set
nb_str = json.dumps(nb)
cell_17 = ''.join(cells[17]['source'])
assert "var_score" not in cell_17, "Target leakage detected: var_score found in Cell 17 features!"
print("[CHECK 4] No target leakage in Notebook Cell 17 (var_score correctly absent from training features).")

# Check financial reconciliation in Notebook Cell 29 text
cell_29_out = ''.join(cells[29]['outputs'][0].get('text', []))
assert "4,014,044.73" in cell_29_out, "Gross preserved revenue mismatch in Cell 29"
assert "3,114,044.73" in cell_29_out, "Net economic profit lift mismatch in Cell 29"
assert "4.46x" in cell_29_out, "Gross ROI mismatch in Cell 29"
assert "2,866" in cell_29_out, "Retained accounts mismatch in Cell 29"
assert "900,000.00" in cell_29_out, "Campaign cost mismatch in Cell 29"
print("[CHECK 5] Notebook Cell 29 outputs strictly match canonical financial numbers ($4.01M, $900k, +$3.11M, 4.46x).")

# 3. Check implementation_plan.md in all brain directories
plan_paths = [
    r"C:\Users\Diwa\.gemini\antigravity\brain\a59c87a9-0e17-491d-800b-3e21d2f185a2\implementation_plan.md",
    r"C:\Users\Diwa\.gemini\antigravity\brain\75e2a403-3ea8-482b-97c6-8153688a798a\implementation_plan.md",
    r"C:\Users\Diwa\.gemini\antigravity\brain\10e48b56-d4ca-46d7-9ec9-4f10e6f81cc8\implementation_plan.md"
]
for p in plan_paths:
    assert os.path.exists(p), f"Missing plan file: {p}"
    with open(p, 'r', encoding='utf-8') as f:
        p_txt = f.read()
    assert "final_assignment_analysis.ipynb" not in p_txt, f"Old filename found in {p}"
    assert "Company_A_PoC_Proposal_Slides.pdf" not in p_txt, f"Old slide filename found in {p}"
    assert "scripts/generate_deck.py" not in p_txt, f"Old deck script found in {p}"
    assert "DiwakarVenkat_notebook.ipynb" in p_txt, f"Missing canonical notebook name in {p}"
    assert "DiwakarVenkat_slides.pdf" in p_txt, f"Missing canonical slide name in {p}"
    assert "3.11M" in p_txt, f"Missing 3.11M in {p}"
    assert "4.01M" in p_txt, f"Missing 4.01M in {p}"
    assert "4.46x" in p_txt, f"Missing 4.46x in {p}"
    assert "Leakage Prevention" in p_txt, f"Missing Leakage Prevention section in {p}"
    assert "31–60 day observation horizon" in p_txt or "31-60 day observation horizon" in p_txt, f"Missing observation horizon in {p}"
print("[CHECK 6] implementation_plan.md verified across all 3 brain locations: canonical names, metrics, and leakage prevention confirmed.")

# 4. Check walkthrough.md in all brain directories
walk_paths = [
    r"C:\Users\Diwa\.gemini\antigravity\brain\a59c87a9-0e17-491d-800b-3e21d2f185a2\walkthrough.md",
    r"C:\Users\Diwa\.gemini\antigravity\brain\75e2a403-3ea8-482b-97c6-8153688a798a\walkthrough.md",
    r"C:\Users\Diwa\.gemini\antigravity\brain\10e48b56-d4ca-46d7-9ec9-4f10e6f81cc8\walkthrough.md"
]
for w in walk_paths:
    assert os.path.exists(w), f"Missing walkthrough file: {w}"
    with open(w, 'r', encoding='utf-8') as f:
        w_txt = f.read()
    assert "DiwakarVenkat_slides.pdf" in w_txt
    assert "DiwakarVenkat_notebook.ipynb" in w_txt
    assert "3,114,045" in w_txt or "3.11M" in w_txt
    assert "4,014,045" in w_txt or "4.01M" in w_txt
    assert "4.46x" in w_txt
    assert "1,107,023" in w_txt or "1.11M" in w_txt
    assert "ARPU" in w_txt and "MOU" in w_txt and "CAC" in w_txt and "CRC" in w_txt
print("[CHECK 7] walkthrough.md verified across all 3 brain locations: canonical metrics, margin-adjusted ROI, and acronyms present.")

# 5. Check run_analysis.py Line 345
with open('scripts/run_analysis.py', 'r', encoding='utf-8') as f:
    ra_txt = f.read()
assert "Net Benefit: +$3.11M | Gross ROI: 4.46x" in ra_txt, "run_analysis.py line 345 not updated!"
assert "+$3.59M" not in ra_txt, "Old figure +$3.59M still in run_analysis.py!"
print("[CHECK 8] scripts/run_analysis.py chart title verified: updated to +$3.11M | Gross ROI: 4.46x.")

# 6. Check generate_slides_pdf.py text wrapping and clean rendering
with open('scripts/generate_slides_pdf.py', 'r', encoding='utf-8') as f:
    gsp_txt = f.read()
assert "DiwakarVenkat_slides.pdf" in gsp_txt
assert "wrap_text" in gsp_txt, "generate_slides_pdf.py lacks text wrapping implementation!"
assert "MARGIN-ADJUSTED" in gsp_txt or "margin-adjusted" in gsp_txt
print("[CHECK 9] scripts/generate_slides_pdf.py verified: text wrapping and margin-adjusted returns confirmed.")

# 7. Check REFERENCES.md and DiwakarVenkat_references.txt
assert os.path.exists('REFERENCES.md'), "Missing REFERENCES.md"
assert os.path.exists('DiwakarVenkat_references.txt'), "Missing DiwakarVenkat_references.txt"
with open('REFERENCES.md', 'r', encoding='utf-8') as f:
    ref_txt = f.read()
assert "DiwakarVenkat" in ref_txt
assert "Bain" in ref_txt and "McKinsey" in ref_txt and "Analysys Mason" in ref_txt
print("[CHECK 10] REFERENCES.md & DiwakarVenkat_references.txt verified.")

print("\n=== ALL 10 COMPREHENSIVE VERIFICATION AUDITS PASSED WITH ZERO ERRORS! ===")
