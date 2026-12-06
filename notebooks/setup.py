import sys
from pathlib import Path

def configurar_ambiente():
    # __file__ é o caminho deste arquivo (notebooks/setup.py)
    raiz_projeto = Path.cwd().parent
    
    if str(raiz_projeto) not in sys.path:
        sys.path.insert(0, str(raiz_projeto))

    return print(f"{raiz_projeto} added to sys.path")