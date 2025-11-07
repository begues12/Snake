# 🖼️ Snake AI - Cuadro Evolutivo

¡Perfecto! Has creado un **cuadro digital evolutivo** donde puedes ver cómo la IA de Snake mejora constantemente con estadísticas en tiempo real y control por botón físico.

## 🎨 ¿Qué es el Cuadro Evolutivo?

Es una **obra de arte interactiva** que:
- ✨ **Nunca se cierra**: Funciona 24/7 como un cuadro digital
- 🧬 **Evoluciona constantemente**: La IA mejora generación tras generación
- 📊 **Muestra estadísticas**: Fitness, especies, progreso en tiempo real
- 🔘 **Control por botón**: Un botón físico para iniciar/pausar/reiniciar
- 🍓 **Optimizado para Raspberry Pi**: Perfecto para un cuadro real

## 🚀 Inicio Rápido

### En PC (desarrollo/pruebas):
```bash
python main.py frame
```

### En Raspberry Pi (cuadro real):
```bash
python main.py frame --raspberry-pi --fullscreen
```

### Modo perpetuo avanzado:
```bash
python perpetual_frame.py
```

## 🎮 Controles del Cuadro

### Botón Físico (Raspberry Pi):
- **🔘 Press simple**: Iniciar/Pausar entrenamiento
- **🔘 Long press (3s)**: Reiniciar entrenamiento desde cero
- **🔘 Double press**: Guardar estado actual

### Controles de Teclado:
- **ESPACIO**: Iniciar/Pausar entrenamiento
- **R**: Reiniciar entrenamiento
- **S**: Guardar sesión actual
- **P**: Toggle modo perpetuo on/off
- **Q**: Salir (solo si no está en modo perpetuo)

## 📊 Panel de Estadísticas

El cuadro muestra constantemente:

### 📈 Evolución Principal:
- **Generación actual**: Número de evoluciones completadas
- **Mejor Fitness**: Mejor puntuación evolutiva alcanzada
- **Fitness Promedio**: Rendimiento promedio de la población
- **Especies**: Diversidad genética actual
- **Mejor Puntuación**: Mejor score en el juego Snake
- **Sin Mejoras**: Generaciones sin progreso

### 📊 Sesión Actual:
- **Juegos Jugados**: Por la IA demo actual
- **Total Simulados**: En toda la sesión de entrenamiento
- **Mejor Esta Sesión**: Mejor puntuación de esta sesión

### 📉 Gráficos en Tiempo Real:
- **Fitness Promedio**: Línea evolutiva del rendimiento
- **Diversidad de Especies**: Barras de variedad genética
- **Barra de Progreso**: Hacia el objetivo de fitness

### 🖼️ Información del Cuadro:
- **Uptime**: Tiempo funcionando continuamente
- **Botón**: Número de veces presionado
- **Auto-starts**: Reinicios automáticos
- **Temperatura**: Del procesador (Raspberry Pi)

## ⚙️ Configuración del Hardware

### 🔌 Conexiones GPIO (Raspberry Pi):

```
Raspberry Pi GPIO:
┌─────────────────┐
│  3V3    5V     │
│  GPIO2  5V     │
│  GPIO3  GND    │
│  GPIO4  GPIO14 │
│  GND    GPIO15 │
│  GPIO17 GPIO18 │◄── 🔘 BOTÓN (Pin 18)
│  GPIO27 GND    │
│  GPIO22 GPIO23 │
│  3V3    GPIO24 │◄── 💡 LED (Pin 24)
│  GPIO10 GND    │
│  GPIO9  GPIO25 │
│  GPIO11 GPIO8  │
│  GND    GPIO7  │
└─────────────────┘
```

### 🛠️ Componentes Necesarios:
- **Botón pulsador** (momentáneo)
- **LED** (opcional, para feedback visual)
- **Resistencia 220Ω** (para el LED)
- **Cables jumper**

### 🔧 Conexiones:
1. **Botón**: GPIO 18 → Botón → GND
2. **LED**: GPIO 24 → Resistencia 220Ω → LED → GND

## 📁 Archivos del Sistema

### 🖼️ Sistema Principal:
- `perpetual_frame.py`: Cuadro evolutivo principal
- `evolutionary_frame.py`: Motor de visualización  
- `frame_config.py`: Sistema de configuración

### ⚙️ Configuración:
- `frame_config.json`: Configuración personalizable
- `install_raspberry_pi.sh`: Instalador para Raspberry Pi

### 📊 Datos Persistentes:
- `saved_models/`: Modelos de IA entrenados
- `saved_models/frame_session.json`: Estado de la sesión
- `logs/frame.log`: Registro del sistema

## 🔧 Configuración Avanzada

### Editar `frame_config.json`:

```json
{
  "display": {
    "window_width": 1024,
    "window_height": 600,
    "fullscreen": false,
    "game_size": 400,
    "target_fps": 30
  },
  "training": {
    "population_size": 40,
    "max_generations": 10000,
    "games_per_genome": 2,
    "mutation_rate": 0.2
  },
  "hardware": {
    "button_pin": 18,
    "led_pin": 24,
    "max_temperature": 75.0,
    "enable_cooling_breaks": true
  }
}
```

### 🍓 Para Raspberry Pi:
```bash
# Instalar todo automáticamente
chmod +x install_raspberry_pi.sh
./install_raspberry_pi.sh

# O manualmente:
sudo apt install python3-pygame python3-numpy
pip install RPi.GPIO
```

## 🎯 Características Especiales

### ❄️ **Sistema de Enfriamiento**:
- Monitorea temperatura automáticamente
- Pausa entrenamiento si hace mucho calor
- LED parpadea durante cooling breaks

### 🔄 **Auto-Restart Inteligente**:
- Inicia entrenamiento automáticamente tras 5 min inactivo
- Recupera sesiones anteriores al iniciar
- Guarda progreso cada 5 minutos

### 🧬 **Evolución Continua**:
- Generaciones infinitas (hasta 10,000 por defecto)
- Mantiene diversidad genética con especies
- Selección natural con fitness adaptativo

### 🎨 **Visualización Artística**:
- Snake con efecto de brillo
- Comida con pulso animado  
- Gráficos en tiempo real
- Colores configurables

## 📱 Modos de Funcionamiento

### 🖼️ **Modo Cuadro (Recomendado)**:
```bash
python main.py frame --raspberry-pi --fullscreen
```
- Perfecto para cuadro de pared
- Pantalla completa automática
- Optimizado para Raspberry Pi

### 💻 **Modo Desarrollo**:
```bash
python main.py frame
```
- Ventana redimensionable
- Fácil para pruebas
- Funciona en cualquier PC

### 🔄 **Modo Perpetuo**:
```bash
python perpetual_frame.py
```
- Máximo control y características
- Sistema de recuperación robusto
- Ideal para instalaciones permanentes

## 🛠️ Instalación en Raspberry Pi

### 🍓 Instalación Automática:
```bash
# Descargar e instalar todo
wget -O install.sh https://tu-repo.com/install_raspberry_pi.sh
chmod +x install.sh
sudo ./install.sh

# Iniciar automáticamente al arrancar
sudo systemctl enable snake-ai-frame
sudo systemctl start snake-ai-frame
```

### 📋 Instalación Manual:
```bash
# 1. Actualizar sistema
sudo apt update && sudo apt upgrade -y

# 2. Instalar dependencias
sudo apt install python3-pygame python3-numpy python3-pip

# 3. Instalar librerías Python
pip3 install RPi.GPIO psutil matplotlib

# 4. Configurar GPIO
sudo usermod -a -G gpio $USER

# 5. Copiar archivos del proyecto
# ... (copiar todos los archivos .py)

# 6. Ejecutar
python3 perpetual_frame.py
```

## 🎨 Personalización Visual

### 🌈 Cambiar Colores:
Edita `frame_config.json`:
```json
{
  "ui": {
    "snake_color": [0, 255, 100],
    "food_color": [255, 100, 100],
    "accent_color": [0, 255, 150],
    "background_color": [15, 15, 25]
  }
}
```

### 📏 Ajustar Tamaños:
```json
{
  "display": {
    "game_size": 400,
    "font_scale": 1.0,
    "target_fps": 30
  }
}
```

### 🎮 Configurar Entrenamiento:
```json
{
  "training": {
    "population_size": 30,
    "mutation_rate": 0.25,
    "games_per_genome": 1
  }
}
```

## 🔍 Solución de Problemas

### ❌ **El botón no funciona**:
```bash
# Probar hardware
python3 test_hardware.py

# Verificar permisos GPIO
groups $USER | grep gpio

# Si no está en gpio:
sudo usermod -a -G gpio $USER
# Luego reiniciar sesión
```

### 🌡️ **Temperatura muy alta**:
- Verifica ventilación
- Reduce `population_size` en config
- Aumenta `cooling_break_duration`

### 🐌 **Rendimiento lento**:
```json
{
  "training": {
    "population_size": 20,
    "games_per_genome": 1
  },
  "display": {
    "target_fps": 20
  }
}
```

### 🖥️ **Problemas de pantalla**:
```bash
# Para pantalla pequeña
python3 main.py frame --raspberry-pi

# Para desarrollo sin fullscreen
python3 main.py frame
```

## 📚 Estructura del Proyecto

```
SnakeAI-Frame/
├── 🖼️ perpetual_frame.py         # Cuadro principal
├── 🎨 evolutionary_frame.py      # Motor de visualización
├── ⚙️ frame_config.py           # Sistema de configuración
├── 🔧 main.py                   # Interfaz de comandos
├── 🧬 genetic_algorithm.py      # Algoritmos evolutivos
├── 🐍 snake_game.py             # Motor del juego Snake
├── 🤖 neural_network.py         # Redes neuronales
├── 📊 trainer.py                # Sistema de entrenamiento
├── 🍓 install_raspberry_pi.sh   # Instalador automático
├── 📁 saved_models/             # Modelos guardados
├── 📈 logs/                     # Registros del sistema
└── ⚙️ frame_config.json         # Configuración personalizable
```

## 🎉 ¡Tu Cuadro Está Listo!

🖼️ **¡Felicidades!** Has creado un cuadro digital evolutivo único donde:

- 🧬 La IA **evoluciona constantemente** ante tus ojos
- 📊 Puedes **ver las estadísticas** en tiempo real
- 🔘 Puedes **controlarlo con un botón** físico
- 🎨 Es una **obra de arte interactiva** que nunca se repite
- 🍓 Funciona **24/7 en Raspberry Pi** como un cuadro real

### 🚀 Para empezar ahora mismo:
```bash
# En tu PC
python main.py frame

# En Raspberry Pi  
python main.py frame --raspberry-pi --fullscreen
```

### 🔘 ¡Presiona el botón y observa la evolución!

---

🎨 **Disfruta tu cuadro evolutivo único** - Cada generación es diferente, ¡la IA nunca deja de aprender! 🧬✨