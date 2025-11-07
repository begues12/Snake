#!/bin/bash
# 🍓 Instalador del Cuadro Evolutivo para Raspberry Pi 🍓
# ====================================================
# 
# Este script instala y configura el Snake AI Evolutionary Frame
# en una Raspberry Pi para funcionar como un cuadro digital 24/7.

set -e  # Salir si hay algún error

echo "🖼️ Snake AI - Instalador para Raspberry Pi"
echo "==========================================="
echo ""

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Funciones de utilidad
print_step() {
    echo -e "${BLUE}[PASO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[⚠]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

# Verificar que se está ejecutando en Raspberry Pi
print_step "Verificando sistema..."
if [[ ! -f /proc/device-tree/model ]] || ! grep -q "Raspberry Pi" /proc/device-tree/model; then
    print_warning "No se detectó Raspberry Pi. ¿Continuar de todos modos? (y/N)"
    read -r response
    if [[ ! "$response" =~ ^[Yy]$ ]]; then
        exit 1
    fi
else
    pi_model=$(cat /proc/device-tree/model)
    print_success "Raspberry Pi detectada: $pi_model"
fi

# Verificar usuario
if [[ $EUID -eq 0 ]]; then
    print_error "No ejecutes este script como root. Usa tu usuario normal."
    exit 1
fi

# Configuración
PROJECT_DIR="/home/$USER/SnakeAI-Frame"
SERVICE_NAME="snake-ai-frame"
PYTHON_CMD="python3"

print_step "Actualizando sistema..."
sudo apt update && sudo apt upgrade -y
print_success "Sistema actualizado"

print_step "Instalando dependencias del sistema..."
sudo apt install -y \
    python3 \
    python3-pip \
    python3-venv \
    git \
    libsdl2-dev \
    libsdl2-image-dev \
    libsdl2-mixer-dev \
    libsdl2-ttf-dev \
    libfreetype6-dev \
    libportmidi-dev \
    libavformat-dev \
    libavcodec-dev \
    libswscale-dev \
    python3-dev \
    python3-setuptools \
    libjpeg-dev \
    zlib1g-dev \
    unzip
print_success "Dependencias instaladas"

# Habilitar GPIO si no está habilitado
if ! groups $USER | grep -q gpio; then
    print_step "Añadiendo usuario al grupo GPIO..."
    sudo usermod -a -G gpio $USER
    print_warning "Necesitas reiniciar la sesión para que los cambios de GPIO tengan efecto"
fi

# Crear directorio del proyecto
print_step "Configurando directorio del proyecto..."
if [[ -d "$PROJECT_DIR" ]]; then
    print_warning "El directorio $PROJECT_DIR ya existe. ¿Sobrescribir? (y/N)"
    read -r response
    if [[ "$response" =~ ^[Yy]$ ]]; then
        rm -rf "$PROJECT_DIR"
    else
        PROJECT_DIR="${PROJECT_DIR}_$(date +%Y%m%d_%H%M%S)"
        print_warning "Usando directorio alternativo: $PROJECT_DIR"
    fi
fi

mkdir -p "$PROJECT_DIR"
cd "$PROJECT_DIR"
print_success "Directorio creado: $PROJECT_DIR"

# Crear entorno virtual
print_step "Creando entorno virtual de Python..."
$PYTHON_CMD -m venv venv
source venv/bin/activate
print_success "Entorno virtual creado"

# Actualizar pip
print_step "Actualizando pip..."
pip install --upgrade pip setuptools wheel
print_success "pip actualizado"

# Instalar dependencias de Python
print_step "Instalando dependencias de Python..."
cat > requirements.txt << EOF
pygame>=2.5.0
numpy>=1.21.0
matplotlib>=3.5.0
psutil>=5.8.0
RPi.GPIO>=0.7.1
pillow>=8.3.0
EOF

pip install -r requirements.txt
print_success "Dependencias de Python instaladas"

# Copiar archivos del proyecto (simular, ya que en realidad los archivos ya están)
print_step "Configurando archivos del proyecto..."

# En un caso real, copiarías los archivos aquí. Para este ejemplo, asumimos que ya están.
# Crear estructura básica si no existe
mkdir -p saved_models
mkdir -p logs
mkdir -p config

# Crear configuración específica para Raspberry Pi
cat > frame_config.json << EOF
{
  "display": {
    "window_width": 800,
    "window_height": 480,
    "fullscreen": true,
    "game_size": 350,
    "target_fps": 25,
    "show_fps": false,
    "auto_save_interval": 300
  },
  "training": {
    "population_size": 30,
    "max_generations": 10000,
    "games_per_genome": 1,
    "mutation_rate": 0.2,
    "crossover_rate": 0.75,
    "use_multiprocessing": false,
    "save_interval": 10,
    "max_game_steps": 300
  },
  "hardware": {
    "button_pin": 18,
    "led_pin": 24,
    "button_debounce_time": 0.3,
    "check_temperature": true,
    "max_temperature": 75.0,
    "enable_cooling_breaks": true,
    "cooling_break_duration": 30
  },
  "ui": {
    "font_scale": 0.8,
    "background_color": [15, 15, 25],
    "accent_color": [0, 255, 150],
    "snake_color": [0, 255, 100],
    "food_color": [255, 100, 100]
  }
}
EOF

print_success "Configuración creada"

# Crear script de inicio
print_step "Creando script de inicio..."
cat > start_frame.sh << 'EOF'
#!/bin/bash
# Script de inicio para el Cuadro Evolutivo

cd "$(dirname "$0")"
source venv/bin/activate

# Configurar variables de entorno
export DISPLAY=:0
export PYGAME_HIDE_SUPPORT_PROMPT=1

# Log con timestamp
exec > >(ts '[%Y-%m-%d %H:%M:%S]' | tee -a logs/frame.log)
exec 2>&1

echo "🖼️ Iniciando Snake AI Evolutionary Frame..."
echo "Directorio: $(pwd)"
echo "Python: $(which python)"
echo "Fecha: $(date)"

# Iniciar el cuadro con reinicio automático
while true; do
    echo "🚀 Iniciando cuadro evolutivo..."
    python perpetual_frame.py
    
    exit_code=$?
    echo "⏹️ Cuadro cerrado con código: $exit_code"
    
    if [ $exit_code -eq 0 ]; then
        echo "✅ Salida limpia, terminando."
        break
    else
        echo "❌ Error detectado, reiniciando en 10 segundos..."
        sleep 10
    fi
done
EOF

chmod +x start_frame.sh
print_success "Script de inicio creado"

# Crear servicio systemd
print_step "Configurando servicio systemd..."
sudo tee /etc/systemd/system/${SERVICE_NAME}.service > /dev/null << EOF
[Unit]
Description=Snake AI Evolutionary Frame
After=graphical-session.target
Wants=graphical-session.target

[Service]
Type=simple
User=$USER
Group=$USER
Environment=DISPLAY=:0
Environment=PYGAME_HIDE_SUPPORT_PROMPT=1
WorkingDirectory=$PROJECT_DIR
ExecStart=$PROJECT_DIR/start_frame.sh
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=graphical-session.target
EOF

# Recargar systemd
sudo systemctl daemon-reload
print_success "Servicio systemd configurado"

# Configurar inicio automático
print_step "Configurando inicio automático..."
sudo systemctl enable ${SERVICE_NAME}.service
print_success "Inicio automático habilitado"

# Configuraciones adicionales de Raspberry Pi
print_step "Aplicando configuraciones específicas de Raspberry Pi..."

# Aumentar memoria GPU si es necesario
if grep -q "gpu_mem=" /boot/config.txt; then
    print_warning "gpu_mem ya está configurado en /boot/config.txt"
else
    echo "gpu_mem=128" | sudo tee -a /boot/config.txt
    print_success "Memoria GPU configurada a 128MB"
fi

# Deshabilitar screensaver para el cuadro
if command -v xset &> /dev/null; then
    echo "xset s off" >> ~/.bashrc
    echo "xset -dpms" >> ~/.bashrc
    echo "xset s noblank" >> ~/.bashrc
    print_success "Screensaver deshabilitado"
fi

# Crear script de prueba de hardware
print_step "Creando script de prueba de hardware..."
cat > test_hardware.py << 'EOF'
#!/usr/bin/env python3
"""Script de prueba de hardware para el cuadro evolutivo"""

import time
import sys

try:
    import RPi.GPIO as GPIO
    print("✅ RPi.GPIO importado correctamente")
    
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    
    # Probar botón (pin 18)
    button_pin = 18
    led_pin = 24
    
    GPIO.setup(button_pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    GPIO.setup(led_pin, GPIO.OUT)
    
    print(f"🔘 Probando botón en pin {button_pin}...")
    print("   Presiona el botón para probarlo (Ctrl+C para salir)")
    
    try:
        while True:
            if GPIO.input(button_pin) == GPIO.LOW:
                print("🔘 ¡Botón presionado!")
                GPIO.output(led_pin, GPIO.HIGH)
                time.sleep(0.2)
                GPIO.output(led_pin, GPIO.LOW)
                time.sleep(0.3)
            time.sleep(0.1)
    
    except KeyboardInterrupt:
        print("\n🛑 Prueba interrumpida")
    
    finally:
        GPIO.cleanup()
        print("🧹 GPIO limpiado")

except ImportError:
    print("❌ RPi.GPIO no disponible")
    sys.exit(1)
except Exception as e:
    print(f"❌ Error: {e}")
    sys.exit(1)
EOF

chmod +x test_hardware.py
print_success "Script de prueba creado"

print_step "Creando documentación..."
cat > README_RaspberryPi.md << 'EOF'
# 🖼️ Snake AI - Cuadro Evolutivo para Raspberry Pi

## 🚀 Inicio Rápido

### Iniciar manualmente:
```bash
cd /home/pi/SnakeAI-Frame
./start_frame.sh
```

### Controlar servicio:
```bash
# Iniciar
sudo systemctl start snake-ai-frame

# Detener
sudo systemctl stop snake-ai-frame

# Ver estado
sudo systemctl status snake-ai-frame

# Ver logs
journalctl -u snake-ai-frame -f
```

## 🔧 Configuración de Hardware

### Conexiones GPIO:
- **Botón**: Pin 18 (GPIO) → GND
- **LED**: Pin 24 (GPIO) → Resistencia 220Ω → GND

### Esquema:
```
Raspberry Pi GPIO:
┌─────────────────┐
│  3V3    5V     │
│  GPIO2  5V     │
│  GPIO3  GND    │
│  GPIO4  GPIO14 │
│  GND    GPIO15 │
│  GPIO17 GPIO18 │◄── Botón
│  GPIO27 GND    │
│  GPIO22 GPIO23 │
│  3V3    GPIO24 │◄── LED
│  GPIO10 GND    │
│  GPIO9  GPIO25 │
│  GPIO11 GPIO8  │
│  GND    GPIO7  │
└─────────────────┘
```

## 🎮 Controles

### Botón Físico:
- **Press simple**: Iniciar/Pausar entrenamiento
- **Long press (3s)**: Reiniciar entrenamiento
- **Double press**: Guardar estado

### Teclado:
- **ESPACIO**: Iniciar/Pausar
- **R**: Reiniciar
- **S**: Guardar
- **Q**: Salir
- **P**: Toggle modo perpetuo

## 📊 Archivos Importantes

- `frame_config.json`: Configuración principal
- `logs/frame.log`: Log del sistema
- `saved_models/`: Modelos entrenados
- `test_hardware.py`: Probar GPIO

## 🔧 Solución de Problemas

### El botón no funciona:
1. Verificar conexiones GPIO
2. Ejecutar: `python test_hardware.py`
3. Verificar permisos GPIO: `groups $USER`

### Pantalla no se ve bien:
1. Editar `frame_config.json`
2. Ajustar `window_width`, `window_height`
3. Cambiar `fullscreen` a `false` para pruebas

### Temperatura alta:
- El sistema pausará automáticamente
- Verificar ventilación
- Ajustar `max_temperature` en config

### Problemas de rendimiento:
1. Reducir `population_size` en config
2. Aumentar `target_fps` tiempo
3. Reducir `game_size`

## 🛠️ Mantenimiento

### Ver logs en tiempo real:
```bash
tail -f logs/frame.log
```

### Reiniciar servicio:
```bash
sudo systemctl restart snake-ai-frame
```

### Backup de modelos:
```bash
tar -czf backup_$(date +%Y%m%d).tar.gz saved_models/
```

## 📞 Soporte

Para problemas, revisa:
1. Logs del sistema
2. Configuración de hardware
3. Temperatura del sistema
4. Conexiones GPIO
EOF

print_success "Documentación creada"

print_step "Creando logs iniciales..."
mkdir -p logs
touch logs/frame.log
print_success "Sistema de logs configurado"

# Instalación completada
echo ""
echo "🎉 ¡Instalación completada!"
echo "=========================="
echo ""
print_success "El Snake AI Evolutionary Frame está listo para usar"
echo ""
echo "📋 Próximos pasos:"
echo "1. Conecta el hardware GPIO según el esquema"
echo "2. Prueba el hardware: ${YELLOW}python test_hardware.py${NC}"
echo "3. Inicia manualmente: ${YELLOW}./start_frame.sh${NC}"
echo "4. O inicia el servicio: ${YELLOW}sudo systemctl start snake-ai-frame${NC}"
echo ""
echo "📚 Documentación completa en: ${BLUE}README_RaspberryPi.md${NC}"
echo ""
print_warning "IMPORTANTE: Reinicia la Raspberry Pi para aplicar todos los cambios"
echo ""
echo "🖼️ ¡Disfruta tu cuadro evolutivo!"