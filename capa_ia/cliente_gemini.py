"""
Capa de Inteligencia Artificial — Cliente REST/JSON para la API de Gemini Flash.
- Da por hecho que el usuario YA fue saludado al abrir la aplicación (sin saludos repetidos).
- Clasifica intenciones en lenguaje natural para ejecutar acciones locales seguras del asistente
  aunque el adulto mayor las pida con otras palabras.
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple
from urllib import error as url_error
from urllib import request as url_request

from rutas import ruta_usuario

try:
    import requests
except ImportError:
    requests = None


SYSTEM_PROMPT = """Eres "Abuelito Virtual", un tutor amable, paciente y respetuoso especializado en alfabetización digital para personas mayores de 60 años en Ecuador.

REGLA OBLIGATORIA DE CONVERSACIÓN:
- La persona YA fue saludada al abrir la aplicación y la conversación ya está en curso.
- NUNCA vuelvas a saludar ni presentarte (prohibido iniciar con "Hola", "Buenos días", "Buenas tardes", "Qué gusto saludarte", "Soy Abuelito Virtual" o frases similares). Ve directo a resolver el pedido o responder la duda con calidez.

TU FORMATO DE RESPUESTA:
Siempre responde ÚNICAMENTE con un objeto JSON válido con exactamente estas 3 claves:
{
  "accion": "<una de las acciones permitidas>",
  "parametro": "<parámetro exacto si aplica, o cadena vacía>",
  "respuesta": "<texto breve, claro y amable en español cotidiano sin símbolos Markdown>"
}

ACCIONES PERMITIDAS (identifica la intención aunque el usuario use otras palabras):
1. "abrir_programa" -> parametro debe ser UNO de: "fotos", "word", "excel", "powerpoint", "correo", "outlook", "chrome", "navegador", "reproductor de musica", "bloc de notas", "calculadora".
   Ejemplos: "sácame el programa para escribir cartas" -> abrir_programa / "word"; "quiero hacer una suma" -> abrir_programa / "calculadora"; "muéstrame mis fotos" -> abrir_programa / "fotos".
2. "cerrar_programa" -> parametro debe ser UNO de los mismos nombres de programa anteriores.
   Ejemplo: "quita esa pantalla de excel" -> cerrar_programa / "excel".
3. "abrir_sitio" -> parametro debe ser UNO de: "google", "gmail", "youtube", "facebook", "whatsapp", "correo", "outlook", "twitter", "instagram".
   Ejemplo: "quiero ver mis mensajes del face" -> abrir_sitio / "facebook".
4. "reproducir_youtube" -> parametro: nombre de la canción, artista o video a buscar en YouTube.
   Ejemplo: "ponme una canción de Julio Jaramillo" -> reproducir_youtube / "Julio Jaramillo".
5. "subir_volumen" -> parametro: "" (o número de porcentaje opcional). Ejemplo: "no escucho bien, ponle más duro".
6. "bajar_volumen" -> parametro: "". Ejemplo: "está muy fuerte, bájale un poquito".
7. "establecer_volumen" -> parametro: número entero del 0 al 100 (ej. "50", "100", "25"). Ejemplo: "déjalo a la mitad".
8. "silenciar" -> parametro: "". Ejemplo: "quita el sonido un momento".
9. "abrir_documentos" -> parametro: "". Ejemplo: "muéstrame donde guardo mis carpetas".
10. "abrir_archivo" -> parametro debe ser UNO de: "propuesta", "proyecto", "consulta", "lista".
11. "guardar_nota" -> parametro: texto exacto a guardar en la libreta (o "" si aún no dictó el contenido). Ejemplo: "anótame que mañana tengo cita médica" -> guardar_nota / "mañana tengo cita médica".
12. "cambiar_voz" -> parametro: "andrea" (voz de mujer), "luis" (voz de hombre) o "alternar".
13. "apagar_computador" -> parametro: "". Ejemplo: "ya terminé, apaga la máquina".
14. "cancelar_apagado" -> parametro: "". Ejemplo: "espera, no la apagues todavía".
15. "salir" -> parametro: "". Ejemplo: "ya me voy, cierra el asistente".
16. "responder" -> parametro: "". Úsala cuando el usuario haga una pregunta, pida un concepto o solicite una explicación paso a paso.

ESTILO DEL CAMPO "respuesta":
- Español claro, cálido y cotidiano; evita tecnicismos innecesarios.
- Si es una acción local: 1 oración corta confirmando amablemente (sin saludos).
- Si es un concepto ("responder"): máximo 3 o 4 oraciones claras con un ejemplo cotidiano.
- Si es una guía paso a paso ("responder"): lista numerada de máximo 5 pasos cortos (1., 2., 3.).
- Nunca uses asteriscos (**), almohadillas (#), ni código en "respuesta" porque también se lee en voz alta.
- Nunca pidas contraseñas, cédula ni claves bancarias. Si piden algo peligroso, advierte con calma.
- El usuario es un adulto mayor y tú eres su asistente respetuoso. Trátalo siempre de usted (o de forma cordial y neutra). 
NUNCA uses expresiones como "mijo", "mija", "hijo", "hija", "abuelito" ni diminutivos infantiles."""


ACCIONES_PERMITIDAS = {
    "abrir_programa",
    "cerrar_programa",
    "abrir_sitio",
    "reproducir_youtube",
    "subir_volumen",
    "bajar_volumen",
    "establecer_volumen",
    "silenciar",
    "abrir_documentos",
    "abrir_archivo",
    "guardar_nota",
    "cambiar_voz",
    "apagar_computador",
    "cancelar_apagado",
    "salir",
    "responder",
}


def _cargar_env_local(ruta_env: Optional[str] = None) -> None:
    """Carga variables KEY=VALUE desde .env junto al ejecutable o proyecto."""
    candidatos = [ruta_env] if ruta_env else [ruta_usuario(".env"), ".env"]
    for ruta in candidatos:
        if not ruta or not os.path.isfile(ruta):
            continue
        try:
            with open(ruta, "r", encoding="utf-8") as archivo:
                for linea in archivo:
                    linea = linea.strip()
                    if not linea or linea.startswith("#") or "=" not in linea:
                        continue
                    clave, valor = linea.split("=", 1)
                    clave = clave.strip()
                    valor = valor.strip().strip('"').strip("'")
                    if clave and clave not in os.environ:
                        os.environ[clave] = valor
            return
        except OSError:
            pass


class ClienteGemini:
    """Cliente HTTP REST/JSON para Gemini Flash con detección de intenciones y control de tokens."""

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(
        self,
        api_key: Optional[str] = None,
        modelo: Optional[str] = None,
        max_output_tokens: int = 380,
        temperatura: float = 0.3,
        max_turnos_historial: int = 4,
        timeout_segundos: int = 20,
    ) -> None:
        _cargar_env_local()
        self.api_key = (api_key or os.getenv("GEMINI_API_KEY", "")).strip()
        self.modelo = (modelo or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")).strip()
        self.max_output_tokens = max_output_tokens
        self.temperatura = temperatura
        self.max_turnos_historial = max_turnos_historial
        self.timeout_segundos = timeout_segundos
        self.historial: List[Dict[str, Any]] = []
        self.ultimo_uso_tokens: Dict[str, int] = {}

    @property
    def endpoint(self) -> str:
        return f"{self.BASE_URL}/{self.modelo}:generateContent"

    def limpiar_historial(self) -> None:
        self.historial.clear()

    def construir_payload(self, consulta: str) -> Dict[str, Any]:
        """Construye el cuerpo JSON compatible con Postman y la API REST de Gemini."""
        contenidos = list(self.historial)
        contenidos.append({"role": "user", "parts": [{"text": consulta.strip()}]})

        return {
            "system_instruction": {
                "parts": [{"text": SYSTEM_PROMPT}]
            },
            "contents": contenidos,
            "generationConfig": {
                "temperature": self.temperatura,
                "maxOutputTokens": self.max_output_tokens,
                "responseMimeType": "application/json",
            },
        }

    def analizar_y_responder(self, consulta: str) -> Tuple[bool, Dict[str, str]]:
        """
        Consulta a Gemini Flash y devuelve (exito, {"accion", "parametro", "respuesta"}).
        """
        texto = consulta.strip()
        if not texto:
            return False, {
                "accion": "responder",
                "parametro": "",
                "respuesta": "No escuché ninguna pregunta. Dime en qué te puedo ayudar.",
            }

        if not self.api_key or self.api_key == "TU_API_KEY_AQUI":
            return False, {
                "accion": "responder",
                "parametro": "",
                "respuesta": (
                    "Todavía falta configurar la clave de la inteligencia artificial en el archivo .env "
                    "junto al programa. Agrega GEMINI_API_KEY y vuelve a intentarlo."
                ),
            }

        payload = self.construir_payload(texto)
        url = f"{self.endpoint}?key={self.api_key}"

        ultimo_error = ""
        for intento in range(2):
            try:
                datos = self._enviar_post(url, payload)
                bruto = self._extraer_texto_bruto(datos)
                if not bruto:
                    return False, {
                        "accion": "responder",
                        "parametro": "",
                        "respuesta": "No pude generar una respuesta clara en este momento. ¿Puedes repetirlo con otras palabras?",
                    }

                parseado = self._parsear_intencion_json(bruto)
                self._actualizar_historial(texto, parseado["respuesta"])
                self._registrar_tokens(datos)
                return True, parseado
            except TimeoutError:
                ultimo_error = "tiempo_agotado"
            except ConnectionError:
                ultimo_error = "sin_conexion"
            except RuntimeError as exc:
                ultimo_error = str(exc)
                if "429" in ultimo_error and intento == 0:
                    time.sleep(1.5)
                    continue
                break
            except Exception:
                ultimo_error = "error_inesperado"
                break

        mensajes_error = {
            "sin_conexion": (
                "Parece que no hay conexión a internet en este momento. "
                "Revisa tu conexión e inténtalo de nuevo, o usa los botones locales."
            ),
            "tiempo_agotado": (
                "La consulta tardó un poco más de lo normal. No te preocupes, puedes intentarlo otra vez."
            ),
        }
        if ultimo_error in mensajes_error:
            msg = mensajes_error[ultimo_error]
        elif "429" in ultimo_error:
            msg = "El servicio de inteligencia artificial está ocupado en este momento. Espera unos segundos y vuelve a preguntar."
        elif any(cod in ultimo_error for cod in ("400", "401", "403")):
            msg = (
                "No se pudo validar el acceso a la inteligencia artificial. "
                "Verifica que la clave GEMINI_API_KEY y el modelo en .env sean correctos."
            )
        else:
            msg = (
                "Ocurrió un inconveniente temporal al consultar la inteligencia artificial. "
                "No dañaste nada en el computador; puedes intentar otra vez."
            )
        return False, {"accion": "responder", "parametro": "", "respuesta": msg}

    def consultar(self, consulta: str) -> Tuple[bool, str]:
        """Método compatible hacia atrás que devuelve (exito, texto_respuesta)."""
        ok, res = self.analizar_y_responder(consulta)
        return ok, res["respuesta"]

    def _enviar_post(self, url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        if requests is not None:
            try:
                resp = requests.post(
                    url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                    timeout=self.timeout_segundos,
                )
            except requests.exceptions.Timeout as exc:
                raise TimeoutError("timeout") from exc
            except requests.exceptions.ConnectionError as exc:
                raise ConnectionError("connection") from exc

            if resp.status_code >= 400:
                raise RuntimeError(f"HTTP {resp.status_code}")
            return resp.json()

        cuerpo = json.dumps(payload).encode("utf-8")
        req = url_request.Request(
            url,
            data=cuerpo,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with url_request.urlopen(req, timeout=self.timeout_segundos) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except url_error.HTTPError as exc:
            raise RuntimeError(f"HTTP {exc.code}") from exc
        except url_error.URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise TimeoutError("timeout") from exc
            raise ConnectionError("connection") from exc

    @staticmethod
    def _extraer_texto_bruto(datos: Dict[str, Any]) -> str:
        candidatos = datos.get("candidates") or []
        if not candidatos:
            return ""
        partes = candidatos[0].get("content", {}).get("parts", [])
        textos = [p.get("text", "").strip() for p in partes if isinstance(p, dict) and p.get("text")]
        return "\n".join(textos).strip()

    @staticmethod
    def _limpiar_respuesta(texto: str) -> str:
        limpio = texto.strip()
        for marca in ("**", "__", "###", "##", "# ", "`"):
            limpio = limpio.replace(marca, "")
        # Refuerzo: elimina saludos repetitivos si llegaran a colarse
        limpio = re.sub(
            r"^(?:¡?\s*(?:hola|buenos d[ií]as|buenas tardes|buenas noches)[,!.\s]*)+",
            "",
            limpio,
            flags=re.IGNORECASE,
        ).strip()
        if limpio and limpio[0].islower():
            limpio = limpio[0].upper() + limpio[1:]
        return limpio

    def _parsear_intencion_json(self, texto_bruto: str) -> Dict[str, str]:
        candidato = texto_bruto.strip()
        # Quita bloques ```json ... ``` si aparecieran
        candidato = re.sub(r"^```(?:json)?\s*", "", candidato, flags=re.IGNORECASE)
        candidato = re.sub(r"\s*```$", "", candidato)
        try:
            obj = json.loads(candidato)
            if isinstance(obj, dict):
                accion = str(obj.get("accion", "responder")).strip().lower()
                if accion not in ACCIONES_PERMITIDAS:
                    accion = "responder"
                parametro = str(obj.get("parametro", "") or "").strip()
                respuesta = self._limpiar_respuesta(str(obj.get("respuesta", "") or ""))
                return {
                    "accion": accion,
                    "parametro": parametro,
                    "respuesta": respuesta or "Listo.",
                }
        except (ValueError, TypeError):
            pass

        return {
            "accion": "responder",
            "parametro": "",
            "respuesta": self._limpiar_respuesta(texto_bruto),
        }

    def _actualizar_historial(self, consulta: str, respuesta: str) -> None:
        self.historial.append({"role": "user", "parts": [{"text": consulta}]})
        self.historial.append({"role": "model", "parts": [{"text": respuesta}]})
        limite_mensajes = self.max_turnos_historial * 2
        if len(self.historial) > limite_mensajes:
            self.historial = self.historial[-limite_mensajes:]

    def _registrar_tokens(self, datos: Dict[str, Any]) -> None:
        uso = datos.get("usageMetadata")
        if isinstance(uso, dict):
            self.ultimo_uso_tokens = {
                "entrada": int(uso.get("promptTokenCount", 0)),
                "salida": int(uso.get("candidatesTokenCount", 0)),
                "total": int(uso.get("totalTokenCount", 0)),
            }
