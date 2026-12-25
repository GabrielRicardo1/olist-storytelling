"""Run the notebooks in order and rebuild the deck.

Usage:
    python reproduce.py            # every scene and the deck
    python reproduce.py 6 7 8      # only the requested scenes (the deck is not rebuilt)
    python reproduce.py --en       # English copies of the charts in figures/en/ (notebooks are not changed)
    python reproduce.py --en 4     # the same, only for scene 4

Scenes 1 to 5 need data/dataset1.csv and data/dataset2.csv (see the README).
Scenes 6 to 8 download the market data on the first run and cache it in data/market/.
"""
import os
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


def run(path, write=True):
    start = time.time()
    nb = nbformat.read(path, as_version=4)
    NotebookClient(nb, timeout=1800, kernel_name='python3',
                   resources={'metadata': {'path': str(path.parent)}}).execute()
    if write:
        nbformat.write(nb, path)
    print(f'  {path.name}: ok in {time.time() - start:.0f}s')


def main(scenes):
    english = '--en' in scenes
    scenes = [s for s in scenes if s != '--en']
    selected = [p for p in NOTEBOOKS if not scenes or p.name.split('-')[1] in scenes]
    missing = [n for n in ['dataset1.csv', 'dataset2.csv'] if not (ROOT / 'data' / n).exists()]
    if missing and any(int(p.name.split('-')[1]) <= 5 for p in selected):
        sys.exit(f'missing {", ".join(missing)} in data/ for scenes 1 to 5 (see the README)')

    if english:
        # the kernel inherits this variable and save() writes figures/en/ instead of figures/
        os.environ['OLIST_FIG_LANG'] = 'en'
        (ROOT / 'figures' / 'en' / 'missing.txt').unlink(missing_ok=True)
        print('English charts:')
        for p in selected:
            run(p, write=False)
        missing = ROOT / 'figures' / 'en' / 'missing.txt'
        if missing.exists():
            print(f'  texts without a translation in notebooks/figures_en.json: see {missing.relative_to(ROOT)}')
        return

    print('notebooks:')
    for p in selected:
        run(p)

    if not scenes:
        print('deck:')
        subprocess.run([sys.executable, str(ROOT / 'presentation' / 'build_slides.py')], check=True)
        print('  to export the PDF and slide images (Windows with PowerPoint): presentation\\export.ps1')


if __name__ == '__main__':
    main(sys.argv[1:])
