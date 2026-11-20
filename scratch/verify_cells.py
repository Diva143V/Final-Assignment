import json
import traceback
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.show = lambda *args, **kwargs: None

with open('DiwakarVenkat_notebook.ipynb', 'r', encoding='utf-8') as f:
    nb = json.load(f)

code_cells = [c for c in nb['cells'] if c['cell_type'] == 'code']
print(f'Total code cells: {len(code_cells)}', flush=True)

globs = {'plt': plt, 'matplotlib': matplotlib}
for i, cell in enumerate(code_cells):
    code = "".join(cell['source'])
    print(f"--- Executing Code Cell {i} ---", flush=True)
    try:
        exec(code, globs)
        print(f"Code Cell {i} executed successfully.", flush=True)
    except Exception as e:
        print(f"ERROR in Code Cell {i}: {e}", flush=True)
        traceback.print_exc()
        sys.exit(1)

print("\n=== ALL 11 CODE CELLS EXECUTED FLAWLESSLY FROM SCRATCH! ===", flush=True)
