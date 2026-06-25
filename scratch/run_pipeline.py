import os
import subprocess
import sys

# Force UTF-8 output to prevent Windows charmap errors with emojis
try:
    sys.stdout.reconfigure(encoding='utf-8')
except AttributeError:
    pass

def run_notebook(nb_name):
    print(f"\n{'='*80}")
    print(f"RUNNING: {nb_name}")
    print(f"{'='*80}\n")
    
    nb_path = os.path.join("notebooks", nb_name)
    py_path = nb_path.replace(".ipynb", ".py")
    
    print("1. Converting to script...")
    subprocess.run([sys.executable, "-m", "jupyter", "nbconvert", "--to", "script", nb_path], check=True)
    
    print("2. Patching script (fixing Jupyter builtins)...")
    with open(py_path, 'r', encoding='utf-8') as f:
        src = f.read()
    
    # Inject a mock display function and fix matplotlib blocking
    src = "import matplotlib\nmatplotlib.use('Agg')\n" + src
    src = "def display(*args, **kwargs):\n    for a in args:\n        print(a)\n\n" + src
    src = src.replace('plt.show()', 'plt.close()')
    
    with open(py_path, 'w', encoding='utf-8') as f:
        f.write(src)
    
    print("3. Executing script...")
    env = os.environ.copy()
    env["PYTHONPATH"] = os.path.abspath(".")
    env["PYTHONIOENCODING"] = "utf-8"
    
    notebooks_dir = os.path.join(os.path.abspath("."), "notebooks")
    
    try:
        process = subprocess.Popen(
            [sys.executable, os.path.basename(py_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='replace',
            env=env,
            cwd=notebooks_dir
        )
        
        for line in process.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            
        process.wait()
        if process.returncode != 0:
            print(f"\nFAILED with return code {process.returncode}")
            return False
            
    finally:
        if os.path.exists(py_path):
            os.remove(py_path)
            
    print(f"\nCOMPLETED: {nb_name}\n")
    return True

if __name__ == "__main__":
    notebooks = [
        "02_hybrid_ml_strategy.ipynb",
        "03_backtesting_and_analysis.ipynb",
        "04_statistical_arbitrage_overlay.ipynb"
    ]
    
    for nb in notebooks:
        if not run_notebook(nb):
            print("Aborting pipeline due to failure.")
            sys.exit(1)
            
    print("\nENTIRE PIPELINE RAN SUCCESSFULLY!")
