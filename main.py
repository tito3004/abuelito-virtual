"""
Punto de entrada principal de Abuelito Virtual (v3).
Ejecutable con `python main.py` o compilado a `AbuelitoVirtual.exe` mediante `generar_exe.bat`.
"""

from __future__ import annotations

import tkinter as tk

from capa_presentacion.interfaz import InterfazAbuelitoVirtual


def main() -> None:
    ventana = tk.Tk()
    InterfazAbuelitoVirtual(ventana)
    ventana.mainloop()


if __name__ == "__main__":
    main()
