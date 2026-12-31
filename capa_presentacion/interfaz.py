"""
Capa de Presentación Accesible — Interfaz gráfica de alto contraste (v3).
Mejoras aplicadas:
- Botones con bordes redondeados (componente BotonRedondeado sobre tk.Canvas)
- Selector accesible de voz humana (Andrea / Luis) en el encabezado con memoria persistente
- Ícono minimalista integrado en la barra de título, barra de tareas y encabezado
- Tipografía sans-serif >= 18 pt, paleta de alto contraste y bloqueo de doble clic accidental
"""

from __future__ import annotations

import os
import threading
import time
import tkinter as tk
from tkinter import messagebox, simpledialog
from typing import Callable, Optional

from capa_logica.comandos import ProcesadorComandos, ResultadoAccion
from capa_voz.voz import MotorVoz
from rutas import ruta_recurso

try:
    import keyboard
except ImportError:
    keyboard = None


COLOR_FONDO = "#F8FAFC"
COLOR_PRIMARIO = "#0F2942"
COLOR_ACENTO = "#1B6B3A"
COLOR_ACENTO_HOVER = "#14532D"
COLOR_BOTON_SEC = "#1E3A5F"
COLOR_BOTON_SEC_HOVER = "#0F2942"
COLOR_ALERTA = "#B45309"
COLOR_ALERTA_HOVER = "#92400E"
COLOR_NEUTRO = "#475569"
COLOR_NEUTRO_HOVER = "#334155"
COLOR_DESHABILITADO = "#94A3B8"
COLOR_TEXTO_CLARO = "#FFFFFF"


class BotonRedondeado(tk.Canvas):
    """Botón accesible con bordes redondeados, efecto hover y estado deshabilitado."""

    def __init__(
        self,
        parent: tk.Widget,
        texto: str,
        comando: Callable[[], None],
        bg_color: str = COLOR_BOTON_SEC,
        hover_color: str = COLOR_BOTON_SEC_HOVER,
        fg_color: str = COLOR_TEXTO_CLARO,
        font: tuple = ("Segoe UI", 16, "bold"),
        radio: int = 16,
        altura: int = 54,
        ancho_min: int = 120,
        parent_bg: Optional[str] = None,
    ) -> None:
        fondo_contenedor = parent_bg or parent.cget("bg")
        super().__init__(
            parent,
            height=altura,
            width=ancho_min,
            bg=fondo_contenedor,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._texto = texto
        self._comando = comando
        self._bg_normal = bg_color
        self._bg_hover = hover_color
        self._fg = fg_color
        self._font = font
        self._radio = radio
        self._habilitado = True
        self._encima = False

        self.bind("<Configure>", lambda _e: self._dibujar())
        self.bind("<Enter>", self._al_entrar)
        self.bind("<Leave>", self._al_salir)
        self.bind("<Button-1>", self._al_clic)
        self._dibujar()

    def _poligono_redondeado(self, x1: int, y1: int, x2: int, y2: int, r: int) -> list:
        r = min(r, max(2, (x2 - x1) // 2), max(2, (y2 - y1) // 2))
        return [
            x1 + r, y1,
            x2 - r, y1,
            x2, y1,
            x2, y1 + r,
            x2, y2 - r,
            x2, y2,
            x2 - r, y2,
            x1 + r, y2,
            x1, y2,
            x1, y2 - r,
            x1, y1 + r,
            x1, y1,
        ]

    def _dibujar(self) -> None:
        self.delete("all")
        ancho = max(self.winfo_width(), int(self["width"]))
        alto = max(self.winfo_height(), int(self["height"]))
        if not self._habilitado:
            color = COLOR_DESHABILITADO
        elif self._encima:
            color = self._bg_hover
        else:
            color = self._bg_normal

        puntos = self._poligono_redondeado(2, 2, ancho - 2, alto - 2, self._radio)
        self.create_polygon(puntos, smooth=True, fill=color, outline="")
        self.create_text(
            ancho // 2,
            alto // 2,
            text=self._texto,
            fill=self._fg,
            font=self._font,
        )

    def _al_entrar(self, _event: tk.Event) -> None:
        if self._habilitado:
            self._encima = True
            self._dibujar()

    def _al_salir(self, _event: tk.Event) -> None:
        self._encima = False
        self._dibujar()

    def _al_clic(self, _event: tk.Event) -> None:
        if self._habilitado and callable(self._comando):
            self._comando()

    def establecer_estado(self, habilitado: bool, texto: Optional[str] = None) -> None:
        self._habilitado = habilitado
        if texto is not None:
            self._texto = texto
        self.configure(cursor="hand2" if habilitado else "arrow")
        self._dibujar()

    def establecer_colores(self, bg_color: str, hover_color: str) -> None:
        self._bg_normal = bg_color
        self._bg_hover = hover_color
        self._dibujar()


class InterfazAbuelitoVirtual:
    """Ventana principal accesible del asistente Abuelito Virtual."""

    MENSAJE_BIENVENIDA = (
        "Hola, soy Abuelito Virtual, tu asistente para aprender a usar el computador.\n\n"
        "Presiona el botón verde HABLAR y dime con tus propias palabras lo que necesitas, "
        "o toca cualquiera de los botones de abajo."
    )

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Abuelito Virtual — Asistente de Alfabetización Digital")
        self.root.geometry("1040x750")
        self.root.minsize(940, 680)
        self.root.configure(bg=COLOR_FONDO)

        self._img_icono_ventana: Optional[tk.PhotoImage] = None
        self._img_icono_header: Optional[tk.PhotoImage] = None
        self._aplicar_icono_ventana()

        self.voz = MotorVoz()
        self.procesador = ProcesadorComandos()
        self._ocupado = False
        self._ultimo_clic = 0.0

        self._construir_interfaz()
        self._actualizar_botones_voz()
        self._registrar_atajo_opcional()

        self.root.protocol("WM_DELETE_WINDOW", self._al_cerrar)
        self.root.after(400, self._saludar_inicio)

    def _aplicar_icono_ventana(self) -> None:
        ruta_ico = ruta_recurso(os.path.join("assets", "abuelito_virtual.ico"))
        ruta_png = ruta_recurso(os.path.join("assets", "abuelito_virtual.png"))

        if os.path.isfile(ruta_ico):
            try:
                self.root.iconbitmap(ruta_ico)
            except Exception:
                pass
        if os.path.isfile(ruta_png):
            try:
                self._img_icono_ventana = tk.PhotoImage(file=ruta_png)
                self.root.iconphoto(True, self._img_icono_ventana)
                self._img_icono_header = self._img_icono_ventana.subsample(4, 4)
            except Exception:
                pass

    def _construir_interfaz(self) -> None:
        # Encabezado con ícono y selector de voz (Andrea / Luis)
        encabezado = tk.Frame(self.root, bg=COLOR_PRIMARIO, padx=24, pady=14)
        encabezado.pack(fill="x")

        izq_header = tk.Frame(encabezado, bg=COLOR_PRIMARIO)
        izq_header.pack(side="left", fill="x", expand=True)

        if self._img_icono_header is not None:
            tk.Label(
                izq_header,
                image=self._img_icono_header,
                bg=COLOR_PRIMARIO,
            ).pack(side="left", padx=(0, 14))

        bloque_titulos = tk.Frame(izq_header, bg=COLOR_PRIMARIO)
        bloque_titulos.pack(side="left", fill="x")

        tk.Label(
            bloque_titulos,
            text="Abuelito Virtual",
            font=("Segoe UI", 24, "bold"),
            bg=COLOR_PRIMARIO,
            fg=COLOR_TEXTO_CLARO,
        ).pack(anchor="w")

        self.lbl_estado = tk.Label(
            bloque_titulos,
            text="Listo para ayudarte. Presiona HABLAR o elige una opción.",
            font=("Segoe UI", 14),
            bg=COLOR_PRIMARIO,
            fg="#E2E8F0",
        )
        self.lbl_estado.pack(anchor="w", pady=(2, 0))

        # Selector de voz natural para el adulto mayor
        der_header = tk.Frame(encabezado, bg=COLOR_PRIMARIO)
        der_header.pack(side="right", padx=(12, 0))

        tk.Label(
            der_header,
            text="Elige la voz:",
            font=("Segoe UI", 12, "bold"),
            bg=COLOR_PRIMARIO,
            fg="#CBD5E1",
        ).pack(anchor="e", pady=(0, 4))

        fila_voces = tk.Frame(der_header, bg=COLOR_PRIMARIO)
        fila_voces.pack(anchor="e")

        self.btn_voz_andrea = BotonRedondeado(
            fila_voces,
            texto="Andrea",
            comando=lambda: self._seleccionar_voz("andrea"),
            bg_color=COLOR_ACENTO,
            hover_color=COLOR_ACENTO_HOVER,
            font=("Segoe UI", 13, "bold"),
            radio=14,
            altura=38,
            ancho_min=105,
            parent_bg=COLOR_PRIMARIO,
        )
        self.btn_voz_andrea.pack(side="left", padx=(0, 8))

        self.btn_voz_luis = BotonRedondeado(
            fila_voces,
            texto="Luis",
            comando=lambda: self._seleccionar_voz("luis"),
            bg_color=COLOR_BOTON_SEC,
            hover_color=COLOR_NEUTRO_HOVER,
            font=("Segoe UI", 13, "bold"),
            radio=14,
            altura=38,
            ancho_min=95,
            parent_bg=COLOR_PRIMARIO,
        )
        self.btn_voz_luis.pack(side="left")

        # Contenedor central
        cuerpo = tk.Frame(self.root, bg=COLOR_FONDO, padx=24, pady=16)
        cuerpo.pack(fill="both", expand=True)

        # Botón principal redondeado de micrófono
        self.btn_hablar = BotonRedondeado(
            cuerpo,
            texto="HABLAR CON EL ASISTENTE (Micrófono)",
            comando=self._accion_hablar,
            bg_color=COLOR_ACENTO,
            hover_color=COLOR_ACENTO_HOVER,
            font=("Segoe UI", 19, "bold"),
            radio=20,
            altura=64,
            parent_bg=COLOR_FONDO,
        )
        self.btn_hablar.pack(fill="x", pady=(0, 14))

        # Área de texto grande de respuesta (alto contraste, 18 pt)
        marco_texto = tk.Frame(cuerpo, bg=COLOR_PRIMARIO, padx=2, pady=2)
        marco_texto.pack(fill="both", expand=True, pady=(0, 14))

        self.caja_respuesta = tk.Text(
            marco_texto,
            font=("Segoe UI", 18),
            bg="#FFFFFF",
            fg=COLOR_PRIMARIO,
            wrap="word",
            padx=16,
            pady=14,
            relief="flat",
            height=6,
            state="disabled",
        )
        barra = tk.Scrollbar(marco_texto, command=self.caja_respuesta.yview)
        self.caja_respuesta.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.caja_respuesta.pack(side="left", fill="both", expand=True)

        # Barra de escritura opcional
        fila_escritura = tk.Frame(cuerpo, bg=COLOR_FONDO)
        fila_escritura.pack(fill="x", pady=(0, 14))

        self.entrada_texto = tk.Entry(
            fila_escritura,
            font=("Segoe UI", 18),
            bg="#FFFFFF",
            fg=COLOR_PRIMARIO,
            relief="solid",
            bd=1,
        )
        self.entrada_texto.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 10))
        self.entrada_texto.bind("<Return>", lambda _e: self._accion_enviar_texto())

        self.btn_enviar = BotonRedondeado(
            fila_escritura,
            texto="Preguntar",
            comando=self._accion_enviar_texto,
            bg_color=COLOR_PRIMARIO,
            hover_color=COLOR_BOTON_SEC,
            font=("Segoe UI", 15, "bold"),
            radio=14,
            altura=48,
            ancho_min=230,
            parent_bg=COLOR_FONDO,
        )
        self.btn_enviar.pack(side="right")

        # Accesos directos principales con bordes redondeados (HU-06)
        grid_accesos = tk.Frame(cuerpo, bg=COLOR_FONDO)
        grid_accesos.pack(fill="x", pady=(0, 12))
        for col in range(3):
            grid_accesos.columnconfigure(col, weight=1, uniform="accesos")

        accesos = [
            ("Abrir Internet", lambda: self._ejecutar_orden_texto("abre google")),
            ("Abrir Documentos", lambda: self._ejecutar_orden_texto("abrir carpeta de documentos")),
            ("Abrir YouTube", lambda: self._ejecutar_orden_texto("abre youtube")),
            ("Escribir Nota", self._accion_escribir_nota_dialogo),
            ("Subir Volumen", lambda: self._ejecutar_orden_texto("sube el volumen")),
            ("Bajar Volumen", lambda: self._ejecutar_orden_texto("baja el volumen")),
        ]
        for idx, (etiqueta, comando) in enumerate(accesos):
            fila = idx // 3
            col = idx % 3
            BotonRedondeado(
                grid_accesos,
                texto=etiqueta,
                comando=comando,
                bg_color=COLOR_BOTON_SEC,
                hover_color=COLOR_BOTON_SEC_HOVER,
                font=("Segoe UI", 15, "bold"),
                radio=16,
                altura=52,
                parent_bg=COLOR_FONDO,
            ).grid(row=fila, column=col, sticky="ew", padx=5, pady=5)

        # Controles permanentes de voz y retorno (HU-09)
        fila_control = tk.Frame(cuerpo, bg=COLOR_FONDO)
        fila_control.pack(fill="x")
        for col in range(3):
            fila_control.columnconfigure(col, weight=1, uniform="control")

        BotonRedondeado(
            fila_control,
            texto="Repetir Explicación",
            comando=self._accion_repetir,
            bg_color=COLOR_PRIMARIO,
            hover_color=COLOR_BOTON_SEC,
            font=("Segoe UI", 15, "bold"),
            radio=16,
            altura=52,
            parent_bg=COLOR_FONDO,
        ).grid(row=0, column=0, sticky="ew", padx=5)

        BotonRedondeado(
            fila_control,
            texto="Detener Voz",
            comando=self._accion_detener_voz,
            bg_color=COLOR_ALERTA,
            hover_color=COLOR_ALERTA_HOVER,
            font=("Segoe UI", 15, "bold"),
            radio=16,
            altura=52,
            parent_bg=COLOR_FONDO,
        ).grid(row=0, column=1, sticky="ew", padx=5)

        BotonRedondeado(
            fila_control,
            texto="Volver al Inicio",
            comando=self._accion_volver_inicio,
            bg_color=COLOR_NEUTRO,
            hover_color=COLOR_NEUTRO_HOVER,
            font=("Segoe UI", 15, "bold"),
            radio=16,
            altura=52,
            parent_bg=COLOR_FONDO,
        ).grid(row=0, column=2, sticky="ew", padx=5)

    # ---- Selector de voz y utilidades ----

    def _actualizar_botones_voz(self) -> None:
        if self.voz.voz_actual == "andrea":
            self.btn_voz_andrea.establecer_colores(COLOR_ACENTO, COLOR_ACENTO_HOVER)
            self.btn_voz_luis.establecer_colores(COLOR_BOTON_SEC, COLOR_NEUTRO_HOVER)
        else:
            self.btn_voz_andrea.establecer_colores(COLOR_BOTON_SEC, COLOR_NEUTRO_HOVER)
            self.btn_voz_luis.establecer_colores(COLOR_ACENTO, COLOR_ACENTO_HOVER)

    def _seleccionar_voz(self, clave: str, anunciar: bool = True) -> None:
        nueva_clave, nombre = self.voz.cambiar_voz(clave)
        self._actualizar_botones_voz()
        self._actualizar_estado(f"Voz seleccionada: {nombre}.")
        if anunciar:
            mensaje = (
                "Perfecto, ahora te hablaré con la voz de Andrea."
                if nueva_clave == "andrea"
                else "Perfecto, ahora te hablaré con la voz de Luis."
            )
            self._mostrar_texto(mensaje)
            self.voz.hablar(mensaje)

    def _permitir_clic(self) -> bool:
        ahora = time.monotonic()
        if ahora - self._ultimo_clic < 0.7:
            return False
        self._ultimo_clic = ahora
        return True

    def _mostrar_texto(self, texto: str) -> None:
        self.caja_respuesta.configure(state="normal")
        self.caja_respuesta.delete("1.0", tk.END)
        self.caja_respuesta.insert("1.0", texto)
        self.caja_respuesta.configure(state="disabled")

    def _actualizar_estado(self, texto: str) -> None:
        self.root.after(0, lambda: self.lbl_estado.configure(text=texto))

    def _saludar_inicio(self) -> None:
        self._mostrar_texto(self.MENSAJE_BIENVENIDA)
        self.voz.hablar(
            "Hola, soy Abuelito Virtual, tu asistente para aprender a usar el computador. "
            "Presiona el botón verde Hablar cuando necesites ayuda."
        )

    def _registrar_atajo_opcional(self) -> None:
        if keyboard is None:
            return
        try:
            keyboard.add_hotkey("win+shift+i", lambda: self.root.after(0, self._accion_hablar))
        except Exception:
            pass

    # ---- Acciones de usuario ----

    def _accion_hablar(self) -> None:
        if not self._permitir_clic() or self._ocupado:
            return
        self._ocupado = True
        self.btn_hablar.establecer_estado(False, "ESCUCHANDO... HABLA CON CALMA")

        def tarea() -> None:
            try:
                ok, texto = self.voz.escuchar(al_cambiar_estado=self._actualizar_estado)
                if not ok:
                    self.root.after(0, lambda: self._mostrar_resultado(ResultadoAccion(texto, "aviso")))
                    return
                self._actualizar_estado(f'Entendí: "{texto}". Procesando...')
                resultado = self.procesador.procesar(texto)
                self.root.after(0, lambda: self._mostrar_resultado(resultado, orden=texto))
            finally:
                self.root.after(0, self._restaurar_boton_hablar)

        threading.Thread(target=tarea, daemon=True).start()

    def _restaurar_boton_hablar(self) -> None:
        self._ocupado = False
        self.btn_hablar.establecer_estado(True, "HABLAR CON EL ASISTENTE (Micrófono)")

    def _accion_enviar_texto(self) -> None:
        if not self._permitir_clic():
            return
        texto = self.entrada_texto.get().strip()
        if not texto:
            return
        self.entrada_texto.delete(0, tk.END)
        self._ejecutar_orden_texto(texto)

    def _ejecutar_orden_texto(self, orden: str) -> None:
        if self._ocupado:
            return
        self._ocupado = True
        self._actualizar_estado(f"Procesando: {orden}...")

        def tarea() -> None:
            try:
                resultado = self.procesador.procesar(orden)
                self.root.after(0, lambda: self._mostrar_resultado(resultado, orden=orden))
            finally:
                self.root.after(0, self._restaurar_boton_hablar)

        threading.Thread(target=tarea, daemon=True).start()

    def _mostrar_resultado(self, resultado: ResultadoAccion, orden: str = "") -> None:
        if resultado.tipo == "cambiar_voz":
            self._seleccionar_voz(resultado.dato or "alternar", anunciar=True)
            return

        encabezado = f"Tú dijiste: {orden}\n\n" if orden else ""
        self._mostrar_texto(f"{encabezado}{resultado.mensaje}")
        self._actualizar_estado("Listo. Puedes repetir la explicación o hacer otra consulta.")
        self.voz.hablar(resultado.mensaje)

        if resultado.tipo == "confirmar_apagado":
            confirmar = messagebox.askyesno(
                "Confirmar apagado",
                "¿Estás seguro de que deseas apagar el computador en 30 segundos?",
            )
            if confirmar:
                res_apagado = self.procesador.ejecutar_apagado()
                self._mostrar_texto(res_apagado.mensaje)
                self.voz.hablar(res_apagado.mensaje)
            else:
                cancelado = "Perfecto, no apagaré el computador."
                self._mostrar_texto(cancelado)
                self.voz.hablar(cancelado)
        elif resultado.tipo == "pedir_nota":
            self._accion_escribir_nota_dialogo()
        elif resultado.tipo == "salir":
            self.root.after(2500, self._al_cerrar)

    def _accion_escribir_nota_dialogo(self) -> None:
        nota = simpledialog.askstring(
            "Escribir nota",
            "Escribe lo que deseas guardar en tu libreta (lista.txt):",
            parent=self.root,
        )
        if nota:
            res = self.procesador.guardar_nota(nota)
            self._mostrar_resultado(res)

    def _accion_repetir(self) -> None:
        if not self._permitir_clic():
            return
        texto = self.voz.repetir_ultima()
        self._mostrar_texto(texto)
        self._actualizar_estado("Repitiendo la última explicación...")

    def _accion_detener_voz(self) -> None:
        self.voz.detener()
        self._actualizar_estado("Voz detenida.")

    def _accion_volver_inicio(self) -> None:
        self.voz.detener()
        self.procesador.ia.limpiar_historial()
        self._mostrar_texto(self.MENSAJE_BIENVENIDA)
        self._actualizar_estado("Volviste al inicio. ¿En qué te puedo ayudar?")

    def _al_cerrar(self) -> None:
        self.voz.detener()
        if keyboard is not None:
            try:
                keyboard.unhook_all_hotkeys()
            except Exception:
                pass
        self.root.destroy()
