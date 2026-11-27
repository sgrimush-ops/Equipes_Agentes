"""Wrapper de compatibilidade: redireciona chamadas antigas para executor_ia.py."""

import runpy
from pathlib import Path

if __name__ == "__main__":
    alvo = Path(__file__).resolve().with_name("executor_ia.py")
    runpy.run_path(str(alvo), run_name="__main__")
