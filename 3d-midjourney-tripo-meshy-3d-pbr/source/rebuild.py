from pathlib import Path
import subprocess,sys
here=Path(__file__).resolve().parent
for script in ('build_island.py','adapt_viewer.py','build_viewer.py'):
    subprocess.run([sys.executable,str(here/script)],check=True)
