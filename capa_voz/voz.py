"""
Capa de Procesamiento de Voz (STT / TTS en hilos concurrentes).
- Motor principal de voz natural: edge-tts (voces neuronales humanas de Ecuador: Andrea y Luis)
- Primer respaldo en línea: gTTS
- Respaldo sin internet: pyttsx3 (Windows SAPI5)
- Permite que el adulto mayor elija entre voz femenina (Andrea) o masculina (Luis) y guarda su preferencia.
"""

from __future__ import annotations

import asyncio
import json
import os
import tempfile
import threading
from typing import Callable, Dict, Optional, Tuple

from rutas import ruta_usuario

try:
    import speech_recognition as sr
except ImportError:
    sr = None

try:
    import edge_tts
except ImportError:
    edge_tts = None

try:
    from gtts import gTTS
except ImportError:
    gTTS = None

try:
    import pygame
except ImportError:
    pygame = None

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None


VOCES_DISPONIBLES: Dict[str, Dict[str, str]] = {
    "andrea": {
        "nombre": "Andrea (Mujer)",
        "edge_id": "es-EC-AndreaNeural",
        "rate": "-8%",
    },
    "luis": {
        "nombre": "Luis (Hombre)",
        "edge_id": "es-EC-LuisNeural",
        "rate": "-8%",
    },
}


class MotorVoz:
    """Gestiona reconocimiento de voz (STT) y síntesis neuronal humana (TTS) sin bloquear la interfaz."""

    def __init__(self, idioma_stt: str = "es-EC", idioma_tts: str = "es") -> None:
        self.idioma_stt = idioma_stt
        self.idioma_tts = idioma_tts
        self.ultima_respuesta: str = ""
        self._ruta_prefs = ruta_usuario("preferencias.json")
        self.voz_actual: str = self._cargar_voz_preferida()

        self._bloqueo_habla = threading.Lock()
        self._hilo_actual: Optional[threading.Thread] = None
        self._detener_evento = threading.Event()
        self._engine_pyttsx3 = None
        self._pygame_listo = False

        if pygame is not None:
            try:
                pygame.mixer.init()
                self._pygame_listo = True
            except Exception:
                self._pygame_listo = False

    def _cargar_voz_preferida(self) -> str:
        try:
            if os.path.isfile(self._ruta_prefs):
                with open(self._ruta_prefs, "r", encoding="utf-8") as f:
                    datos = json.load(f)
                clave = str(datos.get("voz", "andrea")).lower().strip()
                if clave in VOCES_DISPONIBLES:
                    return clave
        except Exception:
            pass
        return "andrea"

    def _guardar_voz_preferida(self, clave: str) -> None:
        try:
            datos = {}
            if os.path.isfile(self._ruta_prefs):
                with open(self._ruta_prefs, "r", encoding="utf-8") as f:
                    datos = json.load(f)
            datos["voz"] = clave
            with open(self._ruta_prefs, "w", encoding="utf-8") as f:
                json.dump(datos, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def cambiar_voz(self, clave: str) -> Tuple[str, str]:
        """Cambia la voz entre 'andrea' y 'luis' (o alterna) y guarda la preferencia."""
        clave_norm = clave.lower().strip()
        if clave_norm == "alternar" or clave_norm not in VOCES_DISPONIBLES:
            clave_norm = "luis" if self.voz_actual == "andrea" else "andrea"
        self.voz_actual = clave_norm
        self._guardar_voz_preferida(clave_norm)
        nombre = VOCES_DISPONIBLES[clave_norm]["nombre"]
        return clave_norm, nombre

    def escuchar(
        self,
        al_cambiar_estado: Optional[Callable[[str], None]] = None,
        timeout: int = 8,
        limite_frase: int = 15,
    ) -> Tuple[bool, str]:
        """Escucha al usuario por micrófono en español con ajuste a ruido ambiental."""
        if sr is None:
            return False, "Falta instalar la librería SpeechRecognition para usar el micrófono."

        self.detener()
        reconocedor = sr.Recognizer()
        reconocedor.pause_threshold = 1.2

        try:
            with sr.Microphone() as fuente:
                if al_cambiar_estado:
                    al_cambiar_estado("Ajustando micrófono al ruido del ambiente...")
                reconocedor.adjust_for_ambient_noise(fuente, duration=0.8)

                if al_cambiar_estado:
                    al_cambiar_estado("Te escucho... habla con calma.")
                audio = reconocedor.listen(fuente, timeout=timeout, phrase_time_limit=limite_frase)

            if al_cambiar_estado:
                al_cambiar_estado("Entendiendo lo que dijiste...")
            texto = reconocedor.recognize_google(audio, language=self.idioma_stt)
            return True, texto.strip()

        except sr.WaitTimeoutError:
            return False, "No escuché tu voz. Cuando estés listo, presiona el botón Hablar nuevamente."
        except sr.UnknownValueError:
            return False, "No logré entender bien lo que dijiste. Por favor, repítelo despacio."
        except sr.RequestError:
            return False, "No pude conectar con el servicio de reconocimiento de voz. Revisa tu internet."
        except OSError:
            return False, "No detecté un micrófono disponible. Verifica que esté conectado."
        except Exception:
            return False, "Hubo un problema momentáneo con el micrófono. Intenta de nuevo."

    def hablar(self, texto: str, guardar_como_ultima: bool = True) -> None:
        """Reproduce texto con voz natural en un hilo concurrente para no congelar la ventana."""
        limpio = " ".join(texto.split()).strip()
        if not limpio:
            return
        if guardar_como_ultima:
            self.ultima_respuesta = limpio

        self.detener()
        self._detener_evento.clear()
        self._hilo_actual = threading.Thread(target=self._reproducir_en_hilo, args=(limpio,), daemon=True)
        self._hilo_actual.start()

    def repetir_ultima(self) -> str:
        """Repite en voz alta la última explicación emitida."""
        if not self.ultima_respuesta:
            aviso = "Todavía no hay una explicación anterior para repetir."
            self.hablar(aviso, guardar_como_ultima=False)
            return aviso
        self.hablar(self.ultima_respuesta, guardar_como_ultima=False)
        return self.ultima_respuesta

    def detener(self) -> None:
        """Detiene la reproducción de voz de forma inmediata."""
        self._detener_evento.set()
        if self._pygame_listo and pygame is not None:
            try:
                if pygame.mixer.music.get_busy():
                    pygame.mixer.music.stop()
                pygame.mixer.music.unload()
            except Exception:
                pass
        if self._engine_pyttsx3 is not None:
            try:
                self._engine_pyttsx3.stop()
            except Exception:
                pass

    def _reproducir_en_hilo(self, texto: str) -> None:
        with self._bloqueo_habla:
            if self._detener_evento.is_set():
                return
            if self._hablar_con_edge_tts(texto):
                return
            if self._hablar_con_gtts(texto):
                return
            self._hablar_con_pyttsx3(texto)

    def _reproducir_mp3(self, ruta_mp3: str) -> bool:
        if not self._pygame_listo or pygame is None:
            return False
        if self._detener_evento.is_set():
            return True
        pygame.mixer.music.load(ruta_mp3)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            if self._detener_evento.is_set():
                pygame.mixer.music.stop()
                break
            pygame.time.Clock().tick(15)
        try:
            pygame.mixer.music.unload()
        except Exception:
            pass
        return True

    def _hablar_con_edge_tts(self, texto: str) -> bool:
        """Genera audio neuronal humano usando edge-tts (es-EC-AndreaNeural / es-EC-LuisNeural)."""
        if edge_tts is None or not self._pygame_listo:
            return False

        ruta_temp = None
        loop = None
        try:
            perfil = VOCES_DISPONIBLES.get(self.voz_actual, VOCES_DISPONIBLES["andrea"])
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
                ruta_temp = tmp.name

            async def _sintetizar() -> None:
                comunicador = edge_tts.Communicate(
                    texto,
                    voice=perfil["edge_id"],
                    rate=perfil["rate"],
                )
                await comunicador.save(ruta_temp)

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_sintetizar())

            return self._reproducir_mp3(ruta_temp)
        except Exception:
            return False
        finally:
            if loop is not None:
                try:
                    loop.close()
                except Exception:
                    pass
            if ruta_temp and os.path.exists(ruta_temp):
                try:
                    os.remove(ruta_temp)
                except OSError:
                    pass

    def _hablar_con_gtts(self, texto: str) -> bool:
        if gTTS is None or not self._pygame_listo:
            return False

        ruta_temp = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
                ruta_temp = tmp.name
            tts = gTTS(text=texto, lang=self.idioma_tts, slow=False)
            tts.save(ruta_temp)
            return self._reproducir_mp3(ruta_temp)
        except Exception:
            return False
        finally:
            if ruta_temp and os.path.exists(ruta_temp):
                try:
                    os.remove(ruta_temp)
                except OSError:
                    pass

    def _hablar_con_pyttsx3(self, texto: str) -> None:
        if pyttsx3 is None:
            return
        try:
            engine = pyttsx3.init()
            self._engine_pyttsx3 = engine
            voces = engine.getProperty("voices") or []
            for voz in voces:
                nombre = f"{getattr(voz, 'name', '')} {getattr(voz, 'id', '')}".lower()
                if "spanish" in nombre or "es-" in nombre or "es_" in nombre or "sabina" in nombre or "helena" in nombre:
                    engine.setProperty("voice", voz.id)
                    break
            engine.setProperty("rate", 145)
            engine.say(texto)
            engine.runAndWait()
        except Exception:
            pass
        finally:
            self._engine_pyttsx3 = None
