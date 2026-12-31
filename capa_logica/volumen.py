"""
Control nativo de volumen en Windows sin programas externos (sin SetVol.exe).
Usa pycaw (Windows Core Audio API) para fijar porcentajes exactos 0-100%,
y cuenta con respaldo nativo vía ctypes (user32.keybd_event) sin dependencias externas.
"""

from __future__ import annotations

import ctypes
import platform
from typing import Optional, Tuple

VK_VOLUME_MUTE = 0xAD
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_UP = 0xAF
KEYEVENTF_KEYUP = 0x0002


class ControladorVolumen:
    """Controla el volumen maestro del sistema sin ejecutables de terceros."""

    def __init__(self) -> None:
        self._es_windows = platform.system() == "Windows"

    def _obtener_interfaz_pycaw(self):
        if not self._es_windows:
            return None
        try:
            from ctypes import POINTER, cast
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

            dispositivos = AudioUtilities.GetSpeakers()
            interfaz = dispositivos.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            return cast(interfaz, POINTER(IAudioEndpointVolume))
        except Exception:
            return None

    def _pulsar_tecla_media(self, vk_code: int, repeticiones: int = 1) -> bool:
        if not self._es_windows:
            return False
        try:
            user32 = ctypes.windll.user32
            for _ in range(max(1, repeticiones)):
                user32.keybd_event(vk_code, 0, 0, 0)
                user32.keybd_event(vk_code, 0, KEYEVENTF_KEYUP, 0)
            return True
        except Exception:
            return False

    def obtener_nivel(self) -> Optional[int]:
        vol = self._obtener_interfaz_pycaw()
        if vol is None:
            return None
        try:
            return int(round(vol.GetMasterVolumeLevelScalar() * 100))
        except Exception:
            return None

    def establecer_nivel(self, porcentaje: int) -> Tuple[bool, str]:
        porcentaje = max(0, min(100, int(porcentaje)))
        vol = self._obtener_interfaz_pycaw()
        if vol is not None:
            try:
                vol.SetMute(0 if porcentaje > 0 else 1, None)
                vol.SetMasterVolumeLevelScalar(porcentaje / 100.0, None)
                return True, f"Listo, puse el volumen al {porcentaje} por ciento."
            except Exception:
                pass

        if self._es_windows:
            self._pulsar_tecla_media(VK_VOLUME_DOWN, repeticiones=50)
            pasos = int(round(porcentaje / 2))
            if pasos > 0:
                self._pulsar_tecla_media(VK_VOLUME_UP, repeticiones=pasos)
            return True, f"Listo, ajusté el volumen cerca del {porcentaje} por ciento."

        return False, "El control de volumen automático solo funciona en Windows."

    def subir(self, paso: int = 10) -> Tuple[bool, str]:
        actual = self.obtener_nivel()
        if actual is not None:
            nuevo = min(100, actual + paso)
            return self.establecer_nivel(nuevo)

        pasos_tecla = max(1, int(round(paso / 2)))
        if self._pulsar_tecla_media(VK_VOLUME_UP, repeticiones=pasos_tecla):
            return True, "Subiendo el volumen."
        return False, "No pude subir el volumen en este sistema."

    def bajar(self, paso: int = 10) -> Tuple[bool, str]:
        actual = self.obtener_nivel()
        if actual is not None:
            nuevo = max(0, actual - paso)
            return self.establecer_nivel(nuevo)

        pasos_tecla = max(1, int(round(paso / 2)))
        if self._pulsar_tecla_media(VK_VOLUME_DOWN, repeticiones=pasos_tecla):
            return True, "Bajando el volumen."
        return False, "No pude bajar el volumen en este sistema."

    def silenciar_o_activar(self) -> Tuple[bool, str]:
        vol = self._obtener_interfaz_pycaw()
        if vol is not None:
            try:
                silenciado = bool(vol.GetMute())
                vol.SetMute(0 if silenciado else 1, None)
                return True, "Activé el sonido nuevamente." if silenciado else "Silencié el volumen del computador."
            except Exception:
                pass

        if self._pulsar_tecla_media(VK_VOLUME_MUTE, repeticiones=1):
            return True, "Cambié el estado de silencio del volumen."
        return False, "No pude cambiar el silencio en este sistema."
