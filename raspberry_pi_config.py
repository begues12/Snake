"""
Configuraciones optimizadas para diferentes tipos de hardware
"""
import multiprocessing as mp
import psutil
import platform

class HardwareConfig:
    """Configuración automática basada en el hardware detectado"""
    
    def __init__(self):
        self.cpu_count = mp.cpu_count()
        self.memory_gb = psutil.virtual_memory().total / (1024**3)
        self.system = platform.system()
        self.machine = platform.machine()
        
        # Detectar si es Raspberry Pi
        self.is_raspberry_pi = self._detect_raspberry_pi()
        
        print(f"Hardware detectado:")
        print(f"  - CPUs: {self.cpu_count}")
        print(f"  - RAM: {self.memory_gb:.1f} GB")
        print(f"  - Sistema: {self.system}")
        print(f"  - Arquitectura: {self.machine}")
        print(f"  - Raspberry Pi: {self.is_raspberry_pi}")
    
    def _detect_raspberry_pi(self) -> bool:
        """Detecta si estamos ejecutando en Raspberry Pi"""
        try:
            # Método 1: Revisar /proc/cpuinfo
            with open('/proc/cpuinfo', 'r') as f:
                cpuinfo = f.read().lower()
                if 'raspberry pi' in cpuinfo or 'bcm' in cpuinfo:
                    return True
        except:
            pass
        
        # Método 2: Revisar arquitectura ARM
        if 'arm' in self.machine.lower():
            return True
        
        # Método 3: Revisar modelo específico
        try:
            with open('/proc/device-tree/model', 'r') as f:
                model = f.read().lower()
                if 'raspberry pi' in model:
                    return True
        except:
            pass
        
        return False
    
    def get_optimal_config(self):
        """Retorna configuración optimizada para el hardware actual"""
        if self.is_raspberry_pi:
            return self._get_raspberry_pi_config()
        elif self.memory_gb < 4:
            return self._get_low_memory_config()
        elif self.cpu_count <= 2:
            return self._get_low_cpu_config()
        else:
            return self._get_standard_config()
    
    def _get_raspberry_pi_config(self):
        """Configuración específica para Raspberry Pi"""
        return {
            'population_size': 60,
            'hidden_layers': [12, 8],
            'max_workers': max(1, self.cpu_count - 1),
            'games_per_genome': 2,
            'max_steps_per_game': 400,
            'window_size': (300, 300),
            'grid_size': 15,
            'fps': 12,
            'save_interval': 15,
            'show_best_every': 10,
            'mutation_rate': 0.2,
            'mutation_strength': 0.3,
            'species_threshold': 2.5,
            'use_multiprocessing': True if self.cpu_count > 1 else False,
            'plot_stats': False,  # Desactivar gráficos para mejor rendimiento
            'max_generations': 300
        }
    
    def _get_low_memory_config(self):
        """Configuración para sistemas con poca memoria"""
        return {
            'population_size': 80,
            'hidden_layers': [16, 10],
            'max_workers': max(1, self.cpu_count - 1),
            'games_per_genome': 2,
            'max_steps_per_game': 500,
            'window_size': (400, 400),
            'grid_size': 20,
            'fps': 15,
            'save_interval': 10,
            'show_best_every': 8,
            'mutation_rate': 0.15,
            'mutation_strength': 0.25,
            'species_threshold': 3.0,
            'use_multiprocessing': True,
            'plot_stats': True,
            'max_generations': 500
        }
    
    def _get_low_cpu_config(self):
        """Configuración para sistemas con pocos CPUs"""
        return {
            'population_size': 100,
            'hidden_layers': [20, 12],
            'max_workers': 1,  # Sin multiprocessing
            'games_per_genome': 3,
            'max_steps_per_game': 600,
            'window_size': (500, 500),
            'grid_size': 25,
            'fps': 20,
            'save_interval': 8,
            'show_best_every': 6,
            'mutation_rate': 0.12,
            'mutation_strength': 0.2,
            'species_threshold': 3.5,
            'use_multiprocessing': False,
            'plot_stats': True,
            'max_generations': 800
        }
    
    def _get_standard_config(self):
        """Configuración estándar para hardware decente"""
        return {
            'population_size': 150,
            'hidden_layers': [24, 16],
            'max_workers': max(2, self.cpu_count - 1),
            'games_per_genome': 3,
            'max_steps_per_game': 800,
            'window_size': (600, 600),
            'grid_size': 30,
            'fps': 25,
            'save_interval': 5,
            'show_best_every': 5,
            'mutation_rate': 0.1,
            'mutation_strength': 0.2,
            'species_threshold': 4.0,
            'use_multiprocessing': True,
            'plot_stats': True,
            'max_generations': 1000
        }

def get_raspberry_pi_optimized_config():
    """Configuración específicamente optimizada para Raspberry Pi"""
    return {
        # Algoritmo genético
        'population_size': 50,  # Población pequeña para menos memoria
        'mutation_rate': 0.25,  # Mayor mutación para compensar población pequeña
        'mutation_strength': 0.4,
        'crossover_rate': 0.7,
        'species_threshold': 2.0,  # Menos especies para simplificar
        'max_stagnation': 25,
        
        # Red neuronal
        'hidden_layers': [10, 6],  # Red muy pequeña
        
        # Entrenamiento
        'max_generations': 200,  # Menos generaciones
        'games_per_genome': 2,   # Menos juegos por evaluación
        'max_steps_per_game': 300,  # Menos pasos por juego
        
        # Sistema
        'max_workers': 2,  # Máximo 2 procesos paralelos
        'use_multiprocessing': True,
        
        # Juego
        'window_width': 240,    # Ventana muy pequeña
        'window_height': 240,
        'grid_size': 12,        # Grilla pequeña
        'fps': 10,              # FPS bajo
        
        # Guardado y visualización
        'save_interval': 20,
        'show_best_every': 15,
        'plot_stats': False,    # Sin gráficos para ahorrar recursos
        
        # Memoria
        'max_memory_usage_mb': 512,  # Límite de memoria
    }

def apply_config_to_classes(config: dict):
    """Aplica la configuración a las clases del juego"""
    from snake_game import SnakeGameConfig
    from trainer import TrainingConfig
    
    # Actualizar configuración del juego
    if 'window_width' in config:
        SnakeGameConfig.WINDOW_WIDTH = config['window_width']
    if 'window_height' in config:
        SnakeGameConfig.WINDOW_HEIGHT = config['window_height']
    if 'grid_size' in config:
        SnakeGameConfig.GRID_SIZE = config['grid_size']
        SnakeGameConfig.GRID_WIDTH = SnakeGameConfig.WINDOW_WIDTH // SnakeGameConfig.GRID_SIZE
        SnakeGameConfig.GRID_HEIGHT = SnakeGameConfig.WINDOW_HEIGHT // SnakeGameConfig.GRID_SIZE
    if 'fps' in config:
        SnakeGameConfig.FPS = config['fps']
    if 'max_steps_per_game' in config:
        SnakeGameConfig.MAX_STEPS_WITHOUT_FOOD = config['max_steps_per_game'] // 2
    
    # Crear configuración de entrenamiento
    training_config = TrainingConfig()
    
    if 'population_size' in config:
        training_config.population_size = config['population_size']
    if 'mutation_rate' in config:
        training_config.mutation_rate = config['mutation_rate']
    if 'mutation_strength' in config:
        training_config.mutation_strength = config['mutation_strength']
    if 'crossover_rate' in config:
        training_config.crossover_rate = config['crossover_rate']
    if 'species_threshold' in config:
        training_config.species_threshold = config['species_threshold']
    if 'max_stagnation' in config:
        training_config.max_stagnation = config['max_stagnation']
    if 'max_generations' in config:
        training_config.max_generations = config['max_generations']
    if 'games_per_genome' in config:
        training_config.games_per_genome = config['games_per_genome']
    if 'max_steps_per_game' in config:
        training_config.max_steps_per_game = config['max_steps_per_game']
    if 'save_interval' in config:
        training_config.save_interval = config['save_interval']
    if 'show_best_every' in config:
        training_config.show_best_every = config['show_best_every']
    if 'plot_stats' in config:
        training_config.plot_stats = config['plot_stats']
    if 'use_multiprocessing' in config:
        training_config.use_multiprocessing = config['use_multiprocessing']
    if 'max_workers' in config:
        training_config.max_workers = config['max_workers']
    
    return training_config

def monitor_system_resources():
    """Monitorea el uso de recursos del sistema"""
    import time
    
    def get_system_stats():
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        temperature = None
        
        # Intentar obtener temperatura (específico para Raspberry Pi)
        try:
            with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                temp_raw = int(f.read().strip())
                temperature = temp_raw / 1000.0  # Convertir a Celsius
        except:
            pass
        
        return {
            'cpu_percent': cpu_percent,
            'memory_percent': memory.percent,
            'memory_available_mb': memory.available / (1024**2),
            'temperature_c': temperature
        }
    
    return get_system_stats

# Configuración global automática
def auto_configure():
    """Configuración automática basada en hardware detectado"""
    hardware = HardwareConfig()
    optimal_config = hardware.get_optimal_config()
    
    print(f"\nAplicando configuración optimizada:")
    for key, value in optimal_config.items():
        print(f"  {key}: {value}")
    
    return apply_config_to_classes(optimal_config)