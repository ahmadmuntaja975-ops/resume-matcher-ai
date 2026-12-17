"""Generate the baseline and run all checks using the active interpreter."""
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    subprocess.run([sys.executable, "src/matcher/data_gen.py", "--seed", "42"],
                   cwd=root, check=True)
    sys.exit(subprocess.call([sys.executable, "-m", "pytest", "-q"], cwd=root))
