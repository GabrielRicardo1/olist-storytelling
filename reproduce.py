"""Run the notebooks in order and rebuild the deck.

Usage:
    python reproduce.py            # every scene and the deck
    python reproduce.py 6 7 8      # only the requested scenes (the deck is not rebuilt)

Scenes 1 to 5 need data/dataset1.csv and data/dataset2.csv (see the README).
Scenes 6 to 8 download the market data on the first run and cache it in data/market/.
"""
import subprocess
import sys
import time
import warnings
from pathlib import Path

import nbformat
from nbclient import NotebookClient

warnings.filterwarnings('ignore', category=RuntimeWarning, module='zmq')  # harmless Jupyter warning on Windows

ROOT = Path(__file__).resolve().parent
NOTEBOOKS = sorted((ROOT / 'notebooks').glob('scene-*.ipynb'), key=lambda p: int(p.name.split('-')[1]))


def run(path):
    start = time.time()
    nb = nbformat.read(path, as_version=4)
    NotebookClient(nb, timeout=1800, kernel_name='python3',
                   resources={'metadata': {'path': str(path.parent)}}).execute()
    nbformat.write(nb, path)
    print(f'  {path.name}: ok in {time.time() - start:.0f}s')


def main(scenes):
    selected = [p for p in NOTEBOOKS if not scenes or p.name.split('-')[1] in scenes]
    missing = [n for n in ['dataset1.csv', 'dataset2.csv'] if not (ROOT / 'data' / n).exists()]
    if missing and any(int(p.name.split('-')[1]) <= 5 for p in selected):
        sys.exit(f'missing {", ".join(missing)} in data/ for scenes 1 to 5 (see the README)')

    print('notebooks:')
    for p in selected:
        run(p)

    if not scenes:
        print('deck:')
        subprocess.run([sys.executable, str(ROOT / 'presentation' / 'build_slides.py')], check=True)
        print('  to export the PDF and slide images (Windows with PowerPoint): presentation\\export.ps1')


if __name__ == '__main__':
    main(sys.argv[1:])
