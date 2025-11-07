# Snake AI con Algoritmos Genéticos 🐍🧬

Un programa avanzado que entrena una Inteligencia Artificial para jugar Snake usando **algoritmos genéticos** y **redes neuronales**. Especialmente optimizado para funcionar eficientemente en **Raspberry Pi**.

## 🌟 Características

- **IA Generativa**: Genera genomas que evolucionan para crear mejores jugadores de Snake
- **Algoritmos Genéticos**: Implementación completa con especiación, mutación, cruzamiento y selección
- **Redes Neuronales**: Red feedforward que aprende a partir de los genomas evolucionados
- **Optimizado para Raspberry Pi**: Configuraciones especiales para hardware limitado
- **Paralelización**: Soporte para multiproceso para acelerar el entrenamiento
- **Visualización**: Gráficos de progreso y demostración del mejor individuo
- **Guardado/Carga**: Sistema completo de persistencia de modelos entrenados

## 🏗️ Arquitectura del Sistema

### Componentes Principales

1. **Motor del Juego** (`snake_game.py`)
   - Implementación completa del juego Snake
   - Sistema de estados para la IA
   - Cálculo de recompensas y fitness

2. **Algoritmos Genéticos** (`genetic_algorithm.py`)
   - Genomas con genes que representan pesos de red neuronal
   - Sistema de especies para mantener diversidad
   - Operadores genéticos: mutación, cruzamiento, selección

3. **Red Neuronal** (`neural_network.py`)
   - Red feedforward con capas ocultas configurables
   - Funciones de activación múltiples
   - Optimizada para predicción rápida

4. **Sistema de Entrenamiento** (`trainer.py`)
   - Bucle de evolución completo
   - Evaluación paralela de población
   - Estadísticas y visualización de progreso

5. **Configuración Adaptativa** (`raspberry_pi_config.py`)
   - Detección automática de hardware
   - Configuraciones optimizadas por tipo de sistema
   - Monitoreo de recursos

### Flujo del Algoritmo

```
1. Inicializar población aleatoria de genomas
2. Para cada generación:
   a. Evaluar cada genoma jugando Snake múltiples veces
   b. Calcular fitness basado en puntuación y supervivencia
   c. Dividir población en especies
   d. Seleccionar padres para reproducción
   e. Crear nueva generación mediante cruzamiento y mutación
3. Repetir hasta convergencia o máximo de generaciones
```

## 📋 Requisitos

### Hardware Mínimo
- **Raspberry Pi 3B+** o superior
- **1GB RAM** (recomendado 2GB+)
- **16GB microSD** clase 10
- **Disipadores** recomendados para entrenamientos largos

### Software
- **Python 3.7+**
- **Raspberry Pi OS** (Bullseye o superior)
- Librerías listadas en `requirements.txt`

## 🚀 Instalación

### En Raspberry Pi

```bash
# 1. Actualizar sistema
sudo apt update && sudo apt upgrade -y

# 2. Instalar dependencias del sistema
sudo apt install python3-pip python3-venv git -y
sudo apt install python3-pygame python3-numpy python3-matplotlib -y

# 3. Clonar/descargar el proyecto
git clone <url-del-repositorio> snake-ai
cd snake-ai

# 4. Crear entorno virtual
python3 -m venv venv
source venv/bin/activate

# 5. Instalar dependencias Python
pip install -r requirements.txt

# 6. Probar instalación
python main.py benchmark
```

### En Windows/Linux/Mac

```bash
# 1. Clonar proyecto
git clone <url-del-repositorio> snake-ai
cd snake-ai

# 2. Crear entorno virtual
python -m venv venv

# Activar entorno (Windows)
venv\Scripts\activate

# Activar entorno (Linux/Mac)
source venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Probar instalación
python main.py benchmark
```

## 🎮 Uso

### Entrenamiento Automático (Recomendado)

```bash
# Configuración automática basada en hardware detectado
python main.py train

# Con monitoreo de recursos
python main.py train --monitor-resources
```

### Entrenamiento Manual

```bash
# Configuración específica para Raspberry Pi
python main.py train --raspberry-pi

# Configuración personalizada
python main.py train --population 50 --generations 200 --workers 2
```

### Jugar con IA Entrenada

```bash
# Cargar automáticamente la mejor IA
python main.py play

# Cargar IA específica
python main.py play --genome-file saved_models/best_genome_gen_100.json

# Modo automático (reinicia juegos automáticamente)
python main.py play --auto-restart
```

### Otros Modos

```bash
# Demostración rápida (10 generaciones)
python main.py demo

# Benchmark de rendimiento
python main.py benchmark

# Ayuda detallada
python main.py --help
```

## 🎛️ Configuración

### Parámetros Principales

| Parámetro | Raspberry Pi | Estándar | Descripción |
|-----------|--------------|----------|-------------|
| `population_size` | 50-80 | 150 | Tamaño de la población |
| `hidden_layers` | [10,6] | [24,16] | Arquitectura de red neuronal |
| `mutation_rate` | 0.25 | 0.1 | Probabilidad de mutación |
| `games_per_genome` | 2 | 3 | Juegos por evaluación |
| `max_workers` | 2 | CPU-1 | Procesos paralelos |

### Configuración Automática

El sistema detecta automáticamente:
- Tipo de hardware (Raspberry Pi, PC estándar, etc.)
- Número de CPUs disponibles
- Cantidad de RAM
- Temperatura del sistema (en Raspberry Pi)

Y ajusta automáticamente todos los parámetros para optimizar rendimiento.

## 📊 Interpretación de Resultados

### Durante el Entrenamiento

```
--- Generación 50/500 ---
Evaluando población...
Mejor fitness: 245.30
Fitness promedio: 89.45
Especies: 8
Tiempo: 12.3s
```

- **Mejor fitness**: Puntuación del mejor individuo
- **Fitness promedio**: Rendimiento promedio de la población
- **Especies**: Diversidad genética (más especies = más diversidad)
- **Tiempo**: Tiempo de evaluación por generación

### Fitness Típicos por Rendimiento

- **0-50**: Serpiente no aprende a evitar paredes
- **50-150**: Aprende supervivencia básica
- **150-300**: Puede encontrar comida ocasionalmente
- **300-500**: Buen jugador, evita su cola
- **500+**: Experto, puede lograr puntuaciones altas

## 🔧 Optimización para Raspberry Pi

### Configuraciones Específicas

1. **Reducción de Población**: 50-80 individuos vs 150 estándar
2. **Red Neuronal Pequeña**: [10,6] vs [24,16] neuronas
3. **Menos Juegos por Evaluación**: 2 vs 3 juegos
4. **FPS Reducido**: 10-12 FPS vs 25 FPS
5. **Sin Gráficos**: Desactivados por defecto para ahorrar memoria

### Monitoreo de Recursos

```bash
# Ejecutar con monitoreo
python main.py train --monitor-resources

# Salida típica:
CPU: 65.2% | RAM: 78.5% | RAM libre: 428MB | Temp: 52.3°C
```

### Consejos de Rendimiento

1. **Usar disipadores**: Evita throttling térmico
2. **MicroSD rápida**: Clase 10 o mejor para I/O
3. **Cerrar apps innecesarias**: Liberar RAM y CPU
4. **Overclocking moderado**: Si tienes refrigeración adecuada
5. **Swap desactivado**: Para SSD, activado para SD

## 📁 Estructura de Archivos

```
snake-ai/
├── main.py                    # Archivo principal
├── snake_game.py             # Motor del juego Snake
├── genetic_algorithm.py      # Algoritmos genéticos
├── neural_network.py         # Red neuronal
├── trainer.py               # Sistema de entrenamiento
├── raspberry_pi_config.py   # Configuraciones optimizadas
├── requirements.txt         # Dependencias Python
├── README.md               # Esta documentación
└── saved_models/           # Modelos entrenados
    ├── best_genome_gen_X.json
    ├── training_stats.json
    └── training_progress.png
```

## 🧬 Explicación Científica

### Algoritmos Genéticos

Los algoritmos genéticos son una técnica de optimización inspirada en la evolución natural:

1. **Genoma**: Array de números reales que representa todos los pesos de la red neuronal
2. **Fitness**: Qué tan bien juega Snake cada individuo
3. **Selección**: Los mejores individuos tienen más probabilidad de reproducirse
4. **Cruzamiento**: Combinar genes de dos padres para crear hijos
5. **Mutación**: Cambios aleatorios para mantener diversidad
6. **Especiación**: Dividir población en grupos similares para evitar convergencia prematura

### Red Neuronal

La red neuronal procesa el estado del juego y decide la acción:

**Entradas (15 valores)**:
- 8 sensores de peligro alrededor de la cabeza
- 4 valores de dirección actual (one-hot)
- 2 valores de dirección hacia comida (x, y)
- 1 distancia a la comida
- 1 longitud de la serpiente

**Salidas (3 acciones)**:
- 0: Mantener dirección
- 1: Girar izquierda
- 2: Girar derecha

### IA Generativa

El sistema es "generativo" porque:
1. **Genera** genomas aleatorios iniciales
2. **Genera** nuevas combinaciones mediante cruzamiento
3. **Genera** variaciones mediante mutación
4. **Genera** comportamientos emergentes no programados explícitamente

## 🐛 Solución de Problemas

### Error: "No module named 'pygame'"

```bash
# Raspberry Pi
sudo apt install python3-pygame

# Otros sistemas
pip install pygame
```

### Error: Memoria insuficiente

1. Reducir `population_size`
2. Activar `plot_stats = False`
3. Reducir `max_workers`
4. Cerrar aplicaciones innecesarias

### Rendimiento lento

1. Verificar que `use_multiprocessing = True`
2. Reducir `games_per_genome`
3. Reducir `max_steps_per_game`
4. Usar `--raspberry-pi` flag

### Sistema se calienta

1. Añadir disipadores
2. Reducir `max_workers`
3. Añadir pausas: `time.sleep(0.1)` en bucles
4. Verificar overclock

## 🚀 Mejoras Futuras

- [ ] Implementar NEAT (NeuroEvolution of Augmenting Topologies)
- [ ] Soporte para múltiples serpientes simultáneas
- [ ] Interfaz web para monitoreo remoto
- [ ] Guardado automático en la nube
- [ ] Competencias entre diferentes modelos
- [ ] Soporte para otros juegos (Pong, Tetris, etc.)

## 📖 Referencias

1. [Genetic Algorithms in Search, Optimization, and Machine Learning](https://www.amazon.com/Genetic-Algorithms-Optimization-Machine-Learning/dp/0201157675)
2. [NEAT: NeuroEvolution of Augmenting Topologies](http://nn.cs.utexas.edu/downloads/papers/stanley.ec02.pdf)
3. [Pygame Documentation](https://www.pygame.org/docs/)
4. [NumPy User Guide](https://numpy.org/doc/stable/user/)

## 📄 Licencia

Este proyecto está bajo licencia MIT. Ver archivo LICENSE para detalles.

## 🤝 Contribuciones

¡Las contribuciones son bienvenidas! Por favor:

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

---

**¡Disfruta entrenando tu propia IA para Snake! 🐍🧠**