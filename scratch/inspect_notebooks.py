import json

def inspect_notebook(filepath, out_file, num_cells=100):
    out_file.write(f"=========================================================================\n")
    out_file.write(f"=== Inspecting {filepath} ===\n")
    out_file.write(f"=========================================================================\n")
    with open(filepath, 'r', encoding='utf-8') as f:
        nb = json.load(f)
    
    cells = nb.get('cells', [])
    out_file.write(f"Total cells: {len(cells)}\n")
    
    code_cell_idx = 0
    for idx, cell in enumerate(cells):
        cell_type = cell.get('cell_type')
        if cell_type == 'code':
            source = "".join(cell.get('source', []))
            out_file.write(f"\n[Code Cell {code_cell_idx} (Cell Index {idx})]\n")
            out_file.write(source)
            out_file.write("\n")
            code_cell_idx += 1
            if code_cell_idx >= num_cells:
                break
        elif cell_type == 'markdown':
            source = "".join(cell.get('source', []))
            out_file.write(f"\n[Markdown Cell (Cell Index {idx})]\n")
            out_file.write(source)
            out_file.write("\n")

if __name__ == '__main__':
    with open('scratch/notebook_contents.txt', 'w', encoding='utf-8') as out_f:
        inspect_notebook('notebooks/02_hybrid_ml_strategy.ipynb', out_f)
        inspect_notebook('notebooks/03_backtesting_and_analysis.ipynb', out_f)
        inspect_notebook('notebooks/04_statistical_arbitrage_overlay.ipynb', out_f)
    print("Done! Check scratch/notebook_contents.txt")
