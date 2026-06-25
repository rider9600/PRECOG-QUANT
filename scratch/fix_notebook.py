import json

with open('notebooks/02_hybrid_ml_strategy.ipynb', 'r', encoding='utf-8') as f:
    nb = json.load(f)

for cell in nb['cells']:
    if cell['cell_type'] == 'code':
        if isinstance(cell['source'], list):
            for i, line in enumerate(cell['source']):
                if 'enumerate(trained_models.items()):' in line:
                    cell['source'][i] = line.replace('for ensemble_idx, (ticker_group, model_dict) in enumerate(trained_models.items()):', 'for ensemble_idx, model_dict in enumerate(trained_models):')
                elif 'tickers_in_group = ticker_group' in line:
                    cell['source'][i] = "        tickers_in_group = model_dict['tickers']\n"
        elif isinstance(cell['source'], str):
            src = cell['source']
            if 'enumerate(trained_models.items()):' in src:
                src = src.replace('for ensemble_idx, (ticker_group, model_dict) in enumerate(trained_models.items()):', 'for ensemble_idx, model_dict in enumerate(trained_models):')
                src = src.replace('tickers_in_group = ticker_group if isinstance(ticker_group, (list, tuple)) else [ticker_group]', "tickers_in_group = model_dict['tickers']")
                cell['source'] = src

with open('notebooks/02_hybrid_ml_strategy.ipynb', 'w', encoding='utf-8') as f:
    json.dump(nb, f, indent=1, ensure_ascii=False)
print("Notebook 02 fixed successfully!")
