# Mira Personalizada (Crosshair Overlay)

Overlay externo ligero en Python para mostrar miras personalizadas sobre juegos *shooter* (CS2, Left 4 Dead 2, Fortnite, etc.), compatible con códigos de miras de **Valorant / OP.GG**.

## Características

- **Sin dependencias externas:** Construido con `tkinter` y `ctypes` (Win32 API).
- **Overlay transparente y *click-through*:** Usa `WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_NOACTIVATE` para no capturar clics ni robar el foco del juego.
- **Compatible con OP.GG:** Pega cualquier código de perfil de [op.gg/es/valorant/crosshairs](https://op.gg/es/valorant/crosshairs).
- **Galería de presets:** Incluye miras populares (TenZ, Demon1, aspas, yay, ScreaM, etc.) y guardado en `presets.json`.
- **Ajustes en vivo:** Escala, opacidad, desplazamiento X/Y, color personalizado, contorno y punto central.
- **Atajos globales:**
  - `F8`: Ocultar / Mostrar mira
  - `F9`: Cambiar al siguiente preset
  - `Insert`: Ocultar / Mostrar panel de configuración

## Uso

```powershell
python main.py
```

### Compilar a `.exe`

Ejecuta `build_exe.bat` (instala PyInstaller y genera `dist\MiraPersonalizada.exe`).

> **Nota:** En juegos antiguos o si usas *Pantalla Completa Exclusiva*, configura el juego en modo **Ventana sin bordes (Borderless Windowed)** para que el overlay sea visible.
