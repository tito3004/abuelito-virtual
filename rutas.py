"""
Utilidad de rutas compatible con ejecución normal (Python) y ejecutable PyInstaller (.exe).
- Los recursos internos (íconos en assets/) se cargan desde sys._MEIPASS si está empaquetado.
- Los archivos editables del usuario (.env, preferencias.json, lista.txt) viven junto al .exe.
"""

from __future__ import annotations

import os
import sys


def directorio_base_recursos() -> str:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return str(sys._MEIPASS)
    return os.path.dirname(os.path.abspath(__file__))


def directorio_usuario() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def ruta_recurso(ruta_relativa: str) -> str:
    return os.path.join(directorio_base_recursos(), ruta_relativa)


def ruta_usuario(nombre_archivo: str) -> str:
    return os.path.join(directorio_usuario(), nombre_archivo)
