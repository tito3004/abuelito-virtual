# Abuelito Virtual (v3 — Voz Neuronal, Intenciones con IA y Ejecutable .exe)

Prototipo de asistente virtual en Python (compatible con Python 3.9–3.12) para la alfabetización digital de adultos mayores de 60 años. Tesis de Ingeniería de Software — Universidad Técnica de Manabí (UTM).

## Novedades de la versión v3
- **Voz natural seleccionable (`capa_voz/voz.py`)**: Usa `edge-tts` con voces neuronales de Ecuador (**Andrea** `es-EC-AndreaNeural` y **Luis** `es-EC-LuisNeural`) seleccionables desde la interfaz o por voz, guardando la preferencia en `preferencias.json`. Respaldo automático con `gTTS` y `pyttsx3` (offline).
- **Prompt sin saludos repetitivos e intenciones naturales (`capa_ia/cliente_gemini.py`, `capa_logica/comandos.py`)**: La IA da por hecho que el usuario ya fue saludado al abrir la app y devuelve JSON estructurado para ejecutar acciones seguras aunque se pidan con otras palabras (ej. *"sácame el programa de escribir cartas"* → Word; *"ponle más duro"* → subir volumen).
- **Interfaz con bordes redondeados e ícono minimalista (`capa_presentacion/interfaz.py`, `assets/`)**: Componente `BotonRedondeado`, ícono propio en barra de título/tareas y selector de voz en el encabezado.
- **Compilación a ejecutable `.exe` (`AbuelitoVirtual.spec`, `generar_exe.bat`)**: Sin ventana de consola y leyendo `.env` desde la misma carpeta del ejecutable.

## Instalación y generación del `.exe` en Windows
1. Instala las dependencias:
   ```powershell
   pip install -r requirements.txt
   ```
2. Copia `.env.example` a `.env` y coloca tu clave real en `GEMINI_API_KEY`.
3. Prueba el programa:
   ```powershell
   python main.py
   ```
4. Para generar el ejecutable final **`dist\AbuelitoVirtual.exe`** (sin consola y con ícono), haz doble clic en **`generar_exe.bat`**. Luego puedes crear un acceso directo de `dist\AbuelitoVirtual.exe` en el escritorio (manteniendo `.env` en la misma carpeta que el `.exe`).
