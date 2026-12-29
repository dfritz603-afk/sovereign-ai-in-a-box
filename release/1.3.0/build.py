"""Distribution build; does not replace the presenter's image ID."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'portable'))
import run
arch = run.preflight()
run.setup(arch, run.CACHE/(arch+'-dist.id'), distribution=True)
