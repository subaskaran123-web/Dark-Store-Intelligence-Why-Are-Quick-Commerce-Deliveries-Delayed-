"""Run the whole project: python run_all.py"""
import subprocess, sys
for script in ["python/01_generate_data.py", "python/02_run_sql.py", "python/03_analysis.py"]:
    print(f"\n=== Running {script} ===")
    subprocess.run([sys.executable, script], check=True)
print("\nDone. Check the data/ and charts/ folders.")
