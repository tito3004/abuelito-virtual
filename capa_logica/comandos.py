"""
Capa de Lógica y Seguridad Local — Procesador de comandos de Abuelito Virtual (v3).
- Atajos locales inmediatos (botones y frases exactas, cero consumo de tokens).
- Intenciones en lenguaje natural interpretadas por Gemini Flash (JSON estructurado) y
  validadas siempre contra una lista blanca segura antes de ejecutarse.
"""

from __future__ import annotations

import datetime
import os
import platform
import re
import subprocess
import unicodedata
import webbrowser
from dataclasses import dataclass
from typing import Dict, Optional
from urllib.parse import quote_plus

from capa_ia.cliente_gemini import ClienteGemini
from capa_logica.volumen import ControladorVolumen
from rutas import ruta_usuario

try:
    import pywhatkit
except ImportError:
    pywhatkit = None


SITIOS_WEB: Dict[str, str] = {
    "google": "https://www.google.com",
    "gmail": "https://mail.google.com",
    "youtube": "https://www.youtube.com",
    "facebook": "https://www.facebook.com",
    "whatsapp": "https://web.whatsapp.com",
    "correo": "https://outlook.live.com",
    "outlook": "https://outlook.live.com",
    "twitter": "https://x.com",
    "x": "https://x.com",
    "instagram": "https://www.instagram.com",
}

PROGRAMAS_WINDOWS: Dict[str, Dict[str, str]] = {
    "fotos": {"abrir": "ms-photos:", "proceso": "Microsoft.Photos.exe"},
    "word": {"abrir": "winword.exe", "proceso": "WINWORD.EXE"},
    "excel": {"abrir": "excel.exe", "proceso": "EXCEL.EXE"},
    "powerpoint": {"abrir": "powerpnt.exe", "proceso": "POWERPNT.EXE"},
    "power point": {"abrir": "powerpnt.exe", "proceso": "POWERPNT.EXE"},
    "correo": {"abrir": "outlookmail:", "proceso": "HxOutlook.exe"},
    "outlook": {"abrir": "outlook.exe", "proceso": "OUTLOOK.EXE"},
    "chrome": {"abrir": "chrome.exe", "proceso": "chrome.exe"},
    "navegador": {"abrir": "chrome.exe", "proceso": "chrome.exe"},
    "reproductor de musica": {"abrir": "wmplayer.exe", "proceso": "wmplayer.exe"},
    "bloc de notas": {"abrir": "notepad.exe", "proceso": "notepad.exe"},
    "calculadora": {"abrir": "calc.exe", "proceso": "CalculatorApp.exe"},
}

ARCHIVOS_LOCALES: Dict[str, str] = {
    "propuesta": "PROPUESTA INNOVADORA.docx",
    "proyecto": "PROYECTO DIDÁCTICO DEMOSTRATIVO.docx",
    "consulta": "La velocidad.docx",
    "lista": "lista.txt",
}

PALABRAS_VOLUMEN: Dict[str, int] = {
    "cero": 0,
    "silencio": 0,
    "uno": 10,
    "dos": 20,
    "tres": 30,
    "cuatro": 40,
    "cinco": 50,
    "seis": 60,
    "siete": 70,
    "ocho": 80,
    "nueve": 90,
    "diez": 100,
    "minimo": 10,
    "bajo": 25,
    "mitad": 50,
    "medio": 50,
    "alto": 75,
    "maximo": 100,
}


def normalizar_texto(texto: str) -> str:
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFD", texto.lower().strip()) if unicodedata.category(c) != "Mn"
    )
    return " ".join(sin_tildes.split())


@dataclass
class ResultadoAccion:
    mensaje: str
    tipo: str = "info"  # info, exito, aviso, ia, confirmar_apagado, pedir_nota, cambiar_voz, salir
    dato: str = ""      # metadato opcional (ej. 'andrea' o 'luis' para cambiar_voz)


class ProcesadorComandos:
    """Interpreta órdenes exactas localmente y delega lenguaje natural libre a Gemini Flash."""

    def __init__(
        self,
        cliente_ia: Optional[ClienteGemini] = None,
        control_volumen: Optional[ControladorVolumen] = None,
        ruta_notas: Optional[str] = None,
    ) -> None:
        self.ia = cliente_ia or ClienteGemini()
        self.volumen = control_volumen or ControladorVolumen()
        self.ruta_notas = ruta_notas or ruta_usuario("lista.txt")
        self._es_windows = platform.system() == "Windows"

    def procesar(self, orden_original: str) -> ResultadoAccion:
        texto = orden_original.strip()
        if not texto:
            return ResultadoAccion("No recibí ninguna instrucción. Por favor, intenta de nuevo.", "aviso")

        norm = normalizar_texto(texto)

        # ---- 1. Atajos locales rápidos (botones y frases directas sin gastar tokens) ----
        if any(p in norm for p in ("desactivate", "cerrar asistente", "salir del asistente", "adios abuelito")):
            return ResultadoAccion("Hasta pronto. Fue un gusto acompañarte hoy.", "salir")

        if any(p in norm for p in ("voz de hombre", "voz masculina", "voz de luis", "pon a luis")):
            return ResultadoAccion("Cambiando a la voz de Luis.", "cambiar_voz", dato="luis")
        if any(p in norm for p in ("voz de mujer", "voz femenina", "voz de andrea", "pon a andrea")):
            return ResultadoAccion("Cambiando a la voz de Andrea.", "cambiar_voz", dato="andrea")
        if "cambia de voz" in norm or "cambiar voz" in norm or "otra voz" in norm:
            return ResultadoAccion("Cambiando la voz del asistente.", "cambiar_voz", dato="alternar")

        if "volumen" in norm or norm in ("silencia", "silenciar", "sin sonido"):
            return self._manejar_volumen(norm)

        if "cancela el apagado" in norm or "cancelar apagado" in norm:
            return self.cancelar_apagado()
        if "apaga el computador" in norm or "apagar el computador" in norm or "apaga la computadora" in norm:
            return ResultadoAccion(
                "Por seguridad, confirma si realmente deseas apagar el computador en 30 segundos.",
                "confirmar_apagado",
            )

        if norm.startswith("reproduce "):
            busqueda = re.sub(r"^reproduce\s+", "", texto, flags=re.IGNORECASE).strip()
            return self.reproducir_youtube(busqueda)

        for sitio in SITIOS_WEB:
            if norm in (f"abre {sitio}", f"abrir {sitio}", f"pagina {sitio}", f"abre la pagina {sitio}"):
                return self.abrir_url(SITIOS_WEB[sitio], sitio.capitalize())

        if norm in ("abrir carpeta de documentos", "carpeta de documentos", "mis documentos", "abre documentos"):
            return self.abrir_documentos()

        if norm.startswith("cierra el programa ") or norm.startswith("cerrar el programa "):
            res_c = self._cerrar_programa(norm)
            if res_c is not None:
                return res_c

        if norm.startswith("abre el programa ") or norm.startswith("abrir el programa "):
            res_a = self._abrir_programa(norm)
            if res_a is not None:
                return res_a

        if norm.startswith("abre el archivo ") or norm.startswith("abrir el archivo "):
            res_arch = self._abrir_archivo(norm)
            if res_arch is not None:
                return res_arch

        if norm.startswith("escribe ") or norm.startswith("anota ") or norm in ("escribe", "escribir nota", "anota"):
            contenido = re.sub(r"^(escribe|anota)(\s+una\s+nota)?\s*", "", texto, flags=re.IGNORECASE).strip()
            if contenido:
                return self.guardar_nota(contenido)
            return ResultadoAccion("Dime qué deseas escribir en tu libreta de notas.", "pedir_nota")

        # ---- 2. Comprensión inteligente con Gemini Flash (lenguaje natural + conceptos) ----
        exito, intencion = self.ia.analizar_y_responder(texto)
        if not exito:
            return ResultadoAccion(intencion["respuesta"], "aviso")

        return self._ejecutar_intencion_ia(
            accion=intencion.get("accion", "responder"),
            parametro=intencion.get("parametro", ""),
            respuesta_ia=intencion.get("respuesta", ""),
        )

    def _ejecutar_intencion_ia(self, accion: str, parametro: str, respuesta_ia: str) -> ResultadoAccion:
        """Ejecuta de forma segura las acciones identificadas por la IA bajo lista blanca."""
        param_norm = normalizar_texto(parametro)

        if accion == "responder":
            return ResultadoAccion(respuesta_ia, "ia")

        if accion == "abrir_programa":
            res = self._abrir_programa(param_norm)
            if res is not None:
                if res.tipo == "exito" and respuesta_ia:
                    return ResultadoAccion(respuesta_ia, "exito")
                return res
            return ResultadoAccion(
                respuesta_ia or "No reconocí ese programa en la lista permitida del asistente.",
                "aviso",
            )

        if accion == "cerrar_programa":
            res = self._cerrar_programa(param_norm)
            if res is not None:
                if res.tipo == "exito" and respuesta_ia:
                    return ResultadoAccion(respuesta_ia, "exito")
                return res
            return ResultadoAccion(respuesta_ia or "No reconocí qué programa deseas cerrar.", "aviso")

        if accion == "abrir_sitio":
            url = SITIOS_WEB.get(param_norm)
            if url:
                res = self.abrir_url(url, param_norm.capitalize())
                return ResultadoAccion(respuesta_ia or res.mensaje, res.tipo)
            res = self.abrir_url("https://www.google.com", "Google")
            return ResultadoAccion(respuesta_ia or res.mensaje, res.tipo)

        if accion == "reproducir_youtube":
            res = self.reproducir_youtube(parametro)
            return ResultadoAccion(respuesta_ia or res.mensaje, res.tipo)

        if accion == "subir_volumen":
            ok, msg = self.volumen.subir(10)
            return ResultadoAccion(respuesta_ia if (ok and respuesta_ia) else msg, "exito" if ok else "aviso")

        if accion == "bajar_volumen":
            ok, msg = self.volumen.bajar(10)
            return ResultadoAccion(respuesta_ia if (ok and respuesta_ia) else msg, "exito" if ok else "aviso")

        if accion == "establecer_volumen":
            match = re.search(r"(\d{1,3})", param_norm)
            nivel = int(match.group(1)) if match else PALABRAS_VOLUMEN.get(param_norm, 50)
            ok, msg = self.volumen.establecer_nivel(nivel)
            return ResultadoAccion(respuesta_ia if (ok and respuesta_ia) else msg, "exito" if ok else "aviso")

        if accion == "silenciar":
            ok, msg = self.volumen.silenciar_o_activar()
            return ResultadoAccion(respuesta_ia if (ok and respuesta_ia) else msg, "exito" if ok else "aviso")

        if accion == "abrir_documentos":
            res = self.abrir_documentos()
            return ResultadoAccion(respuesta_ia if (res.tipo == "exito" and respuesta_ia) else res.mensaje, res.tipo)

        if accion == "abrir_archivo":
            res = self._abrir_archivo(param_norm)
            if res is not None:
                return ResultadoAccion(respuesta_ia if (res.tipo == "exito" and respuesta_ia) else res.mensaje, res.tipo)
            return ResultadoAccion("No encontré ese archivo en la lista permitida.", "aviso")

        if accion == "guardar_nota":
            if parametro.strip():
                res = self.guardar_nota(parametro.strip())
                return ResultadoAccion(respuesta_ia if (res.tipo == "exito" and respuesta_ia) else res.mensaje, res.tipo)
            return ResultadoAccion(respuesta_ia or "Dime qué deseas escribir en tu libreta de notas.", "pedir_nota")

        if accion == "cambiar_voz":
            objetivo = param_norm if param_norm in ("andrea", "luis", "alternar") else "alternar"
            return ResultadoAccion(respuesta_ia or "Cambiando la voz del asistente.", "cambiar_voz", dato=objetivo)

        if accion == "apagar_computador":
            return ResultadoAccion(
                "Por seguridad, confirma si realmente deseas apagar el computador en 30 segundos.",
                "confirmar_apagado",
            )

        if accion == "cancelar_apagado":
            res = self.cancelar_apagado()
            return ResultadoAccion(respuesta_ia or res.mensaje, res.tipo)

        if accion == "salir":
            return ResultadoAccion(respuesta_ia or "Hasta pronto. Fue un gusto acompañarte hoy.", "salir")

        return ResultadoAccion(respuesta_ia, "ia")

    # ---- Acciones concretas ----

    def _manejar_volumen(self, norm: str) -> ResultadoAccion:
        if "silencia" in norm or "sin sonido" in norm or "quitar sonido" in norm:
            ok, msg = self.volumen.silenciar_o_activar()
            return ResultadoAccion(msg, "exito" if ok else "aviso")
        if "sube" in norm or "subir" in norm or "aumenta" in norm or "mas volumen" in norm:
            ok, msg = self.volumen.subir(10)
            return ResultadoAccion(msg, "exito" if ok else "aviso")
        if "baja" in norm or "bajar" in norm or "disminuye" in norm or "menos volumen" in norm:
            ok, msg = self.volumen.bajar(10)
            return ResultadoAccion(msg, "exito" if ok else "aviso")

        coincidencia = re.search(r"(\d{1,3})\s*%?", norm)
        if coincidencia:
            valor = int(coincidencia.group(1))
            if "%" not in norm and 1 <= valor <= 10:
                valor = valor * 10
            ok, msg = self.volumen.establecer_nivel(valor)
            return ResultadoAccion(msg, "exito" if ok else "aviso")

        for palabra, nivel in PALABRAS_VOLUMEN.items():
            if re.search(rf"\b{re.escape(palabra)}\b", norm):
                ok, msg = self.volumen.establecer_nivel(nivel)
                return ResultadoAccion(msg, "exito" if ok else "aviso")

        return ResultadoAccion(
            "Puedes decirme: sube el volumen, baja el volumen, silencia, o pon el volumen al 50 por ciento.",
            "info",
        )

    def reproducir_youtube(self, busqueda: str) -> ResultadoAccion:
        if not busqueda:
            webbrowser.open("https://www.youtube.com")
            return ResultadoAccion("Abrí YouTube para ti.", "exito")

        if pywhatkit is not None:
            try:
                pywhatkit.playonyt(busqueda)
                return ResultadoAccion(f"Reproduciendo {busqueda} en YouTube.", "exito")
            except Exception:
                pass

        url = f"https://www.youtube.com/results?search_query={quote_plus(busqueda)}"
        webbrowser.open(url)
        return ResultadoAccion(f"Abrí YouTube buscando {busqueda}.", "exito")

    def abrir_url(self, url: str, nombre: str) -> ResultadoAccion:
        try:
            webbrowser.open(url)
            return ResultadoAccion(f"Listo, abrí {nombre} en tu navegador.", "exito")
        except Exception:
            return ResultadoAccion(f"No pude abrir {nombre} en este momento.", "aviso")

    def _abrir_programa(self, norm: str) -> Optional[ResultadoAccion]:
        for nombre, datos in PROGRAMAS_WINDOWS.items():
            if nombre in norm:
                if not self._es_windows:
                    return ResultadoAccion(f"El lanzamiento directo de {nombre} está preparado para Windows.", "aviso")
                try:
                    objetivo = datos["abrir"]
                    if objetivo.endswith(":"):
                        os.startfile(objetivo)
                    else:
                        subprocess.Popen(["cmd", "/c", "start", "", objetivo], shell=False)
                    return ResultadoAccion(f"Abriendo {nombre}. Espera unos segundos mientras aparece en pantalla.", "exito")
                except Exception:
                    return ResultadoAccion(
                        f"No encontré el programa {nombre} instalado en este computador.",
                        "aviso",
                    )
        return None

    def _cerrar_programa(self, norm: str) -> Optional[ResultadoAccion]:
        for nombre, datos in PROGRAMAS_WINDOWS.items():
            if nombre in norm:
                if not self._es_windows:
                    return ResultadoAccion(f"Cerrar {nombre} automáticamente está preparado para Windows.", "aviso")
                try:
                    resultado = subprocess.run(
                        ["taskkill", "/IM", datos["proceso"]],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    if resultado.returncode == 0:
                        return ResultadoAccion(f"Listo, cerré el programa {nombre}.", "exito")
                    return ResultadoAccion(f"El programa {nombre} no estaba abierto en este momento.", "info")
                except Exception:
                    return ResultadoAccion(f"No pude cerrar {nombre}. Puedes cerrarlo con la X en la esquina superior.", "aviso")
        return None

    def abrir_documentos(self) -> ResultadoAccion:
        ruta_docs = os.path.join(os.path.expanduser("~"), "Documents")
        if not os.path.isdir(ruta_docs):
            ruta_docs = os.path.expanduser("~")
        try:
            if self._es_windows:
                os.startfile(ruta_docs)
            else:
                subprocess.Popen(["xdg-open", ruta_docs])
            return ResultadoAccion("Abrí tu carpeta de Documentos.", "exito")
        except Exception:
            return ResultadoAccion("No pude abrir la carpeta de Documentos en este momento.", "aviso")

    def _abrir_archivo(self, norm: str) -> Optional[ResultadoAccion]:
        for clave, nombre_archivo in ARCHIVOS_LOCALES.items():
            if clave in norm:
                ruta_archivo = ruta_usuario(nombre_archivo)
                if not os.path.exists(ruta_archivo):
                    ruta_archivo = nombre_archivo
                if not os.path.exists(ruta_archivo):
                    return ResultadoAccion(
                        f"No encontré el archivo {nombre_archivo} en la carpeta del asistente.",
                        "aviso",
                    )
                try:
                    if self._es_windows:
                        os.startfile(ruta_archivo)
                    else:
                        subprocess.Popen(["xdg-open", ruta_archivo])
                    return ResultadoAccion(f"Abriendo el archivo {clave}.", "exito")
                except Exception:
                    return ResultadoAccion(f"No pude abrir el archivo {clave}.", "aviso")
        return None

    def guardar_nota(self, texto: str) -> ResultadoAccion:
        limpio = texto.strip()
        if not limpio:
            return ResultadoAccion("La nota estaba vacía, no se guardó nada.", "aviso")
        fecha = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        try:
            with open(self.ruta_notas, "a", encoding="utf-8") as archivo:
                archivo.write(f"[{fecha}] {limpio}\n")
            if self._es_windows and os.path.exists(self.ruta_notas):
                try:
                    os.startfile(self.ruta_notas)
                except Exception:
                    pass
            return ResultadoAccion(f"Guardé tu nota en lista.txt: {limpio}", "exito")
        except OSError:
            return ResultadoAccion("No pude guardar la nota en este momento.", "aviso")

    def ejecutar_apagado(self) -> ResultadoAccion:
        if not self._es_windows:
            return ResultadoAccion("El apagado automático solo está disponible en Windows.", "aviso")
        try:
            subprocess.run(["shutdown", "/s", "/t", "30"], check=False)
            return ResultadoAccion(
                "El computador se apagará en 30 segundos. Si cambiaste de idea, di: cancela el apagado.",
                "aviso",
            )
        except Exception:
            return ResultadoAccion("No pude iniciar el apagado automático.", "aviso")

    def cancelar_apagado(self) -> ResultadoAccion:
        if not self._es_windows:
            return ResultadoAccion("No hay ningún apagado programado.", "info")
        subprocess.run(["shutdown", "/a"], check=False)
        return ResultadoAccion("Listo, cancelé el apagado del computador. Todo sigue encendido.", "exito")
