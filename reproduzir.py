"""Roda os notebooks em ordem e monta a apresentação de novo.

Uso:
    python reproduzir.py            # todas as cenas e a apresentação
    python reproduzir.py 6 7 8      # só as cenas pedidas (sem refazer a apresentação)

As cenas 1 a 5 precisam de dados/dataset1.csv e dados/dataset2.csv (ver README).
As cenas 6 a 8 baixam os dados de mercado na primeira execução e guardam em dados/mercado/.
"""
import subprocess
import sys
import time
import warnings
from pathlib import Path

import nbformat
from nbclient import NotebookClient

warnings.filterwarnings('ignore', category=RuntimeWarning, module='zmq')  # aviso do Jupyter no Windows, sem efeito

RAIZ = Path(__file__).resolve().parent
NOTEBOOKS = sorted((RAIZ / 'notebooks').glob('cena-*.ipynb'), key=lambda p: int(p.name.split('-')[1]))


def rodar(caminho):
    inicio = time.time()
    nb = nbformat.read(caminho, as_version=4)
    NotebookClient(nb, timeout=1800, kernel_name='python3',
                   resources={'metadata': {'path': str(caminho.parent)}}).execute()
    nbformat.write(nb, caminho)
    print(f'  {caminho.name}: ok em {time.time() - inicio:.0f}s')


def main(cenas):
    escolhidos = [p for p in NOTEBOOKS if not cenas or p.name.split('-')[1] in cenas]
    faltando = [n for n in ['dataset1.csv', 'dataset2.csv'] if not (RAIZ / 'dados' / n).exists()]
    if faltando and any(int(p.name.split('-')[1]) <= 5 for p in escolhidos):
        sys.exit(f'faltam {", ".join(faltando)} em dados/ para as cenas 1 a 5 (ver README)')

    print('notebooks:')
    for p in escolhidos:
        rodar(p)

    if not cenas:
        print('apresentação:')
        subprocess.run([sys.executable, str(RAIZ / 'apresentacao' / 'gerar_slides.py')], check=True)
        print('  para exportar PDF e imagens dos slides (Windows com PowerPoint): apresentacao\\exportar.ps1')


if __name__ == '__main__':
    main(sys.argv[1:])
