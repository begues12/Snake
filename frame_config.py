"""
Configuración del Cuadro Evolutivo
=================================

Configuraciones específicas para el funcionamiento como cuadro digital
en Raspberry Pi, optimizado para funcionamiento 24/7.
"""

import json
import os
from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional

@dataclass
class FrameDisplayConfig:
    """Configuración de visualización del cuadro"""
    
    # Dimensiones de pantalla
    window_width: int = 1024
    window_height: int = 600
    fullscreen: bool = False
    
    # Área del juego
    game_size: int = 400
    cell_size: int = 20
    
    # Frecuencias de actualización
    target_fps: int = 30
    training_update_interval: float = 0.1  # segundos
    demo_game_speed: float = 0.05  # segundos entre movimientos
    
    # Interfaz
    show_fps: bool = True
    show_debug_info: bool = False
    auto_save_interval: int = 300  # 5 minutos
    
    # Efectos visuales
    enable_snake_glow: bool = True
    enable_food_pulse: bool = True
    enable_grid_lines: bool = True
    grid_opacity: float = 0.3

@dataclass
class FrameTrainingConfig:
    """Configuración específica de entrenamiento para el cuadro"""
    
    # Población y generaciones
    population_size: int = 40
    max_generations: int = 10000
    games_per_genome: int = 2
    
    # Evolución
    mutation_rate: float = 0.2
    crossover_rate: float = 0.75
    species_threshold: float = 2.5
    max_stagnation: int = 25
    
    # Optimizaciones
    use_multiprocessing: bool = False  # Desactivado para visualización
    max_game_steps: int = 400
    fitness_threshold: float = 1000.0
    
    # Guardado automático
    save_interval: int = 10  # cada N generaciones
    keep_best_models: int = 5

@dataclass
class FrameHardwareConfig:
    """Configuración de hardware para Raspberry Pi"""
    
    # GPIO
    button_pin: int = 18
    led_pin: int = 24
    button_debounce_time: float = 0.3
    
    # Monitoreo de sistema
    check_temperature: bool = True
    max_temperature: float = 75.0  # °C
    enable_cooling_breaks: bool = True
    cooling_break_duration: int = 30  # segundos
    
    # Memoria
    gc_frequency: int = 100  # cada N generaciones
    max_memory_usage: float = 0.8  # 80% de RAM
    
    # Rendimiento
    cpu_priority: int = -5  # nice value
    enable_gpu_acceleration: bool = True

@dataclass
class FrameUIConfig:
    """Configuración de la interfaz de usuario"""
    
    # Colores (RGB)
    background_color: tuple = (15, 15, 25)
    game_background_color: tuple = (25, 25, 35)
    stats_background_color: tuple = (20, 20, 30)
    
    text_primary_color: tuple = (255, 255, 255)
    text_secondary_color: tuple = (180, 180, 200)
    accent_color: tuple = (0, 255, 150)
    warning_color: tuple = (255, 150, 0)
    danger_color: tuple = (255, 100, 100)
    
    # Snake
    snake_color: tuple = (0, 255, 100)
    snake_head_color: tuple = (50, 255, 150)
    food_color: tuple = (255, 100, 100)
    
    # Gráficos
    graph_line_color: tuple = (0, 255, 150)
    graph_background_color: tuple = (50, 50, 60)
    progress_fill_color: tuple = (0, 200, 255)
    
    # Fuentes
    font_scale: float = 1.0  # Factor de escala para todas las fuentes
    title_size: int = 48
    large_size: int = 32
    medium_size: int = 24
    small_size: int = 18

class FrameConfig:
    """Configuración principal del cuadro evolutivo"""
    
    def __init__(self, config_file: str = "frame_config.json"):
        self.config_file = config_file
        
        # Configuraciones por defecto
        self.display = FrameDisplayConfig()
        self.training = FrameTrainingConfig()
        self.hardware = FrameHardwareConfig()
        self.ui = FrameUIConfig()
        
        # Cargar configuración si existe
        self.load_config()
    
    def load_config(self) -> bool:
        """Carga configuración desde archivo"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Actualizar configuraciones
                if 'display' in data:
                    self.display = FrameDisplayConfig(**data['display'])
                if 'training' in data:
                    self.training = FrameTrainingConfig(**data['training'])
                if 'hardware' in data:
                    self.hardware = FrameHardwareConfig(**data['hardware'])
                if 'ui' in data:
                    # Convertir listas a tuplas para colores
                    ui_data = data['ui']
                    for key, value in ui_data.items():
                        if key.endswith('_color') and isinstance(value, list):
                            ui_data[key] = tuple(value)
                    self.ui = FrameUIConfig(**ui_data)
                
                print(f"✅ Configuración cargada desde {self.config_file}")
                return True
                
        except Exception as e:
            print(f"⚠️  Error cargando configuración: {e}")
            print("   Usando configuración por defecto")
        
        return False
    
    def save_config(self) -> bool:
        """Guarda configuración actual a archivo"""
        try:
            config_data = {
                'display': asdict(self.display),
                'training': asdict(self.training),
                'hardware': asdict(self.hardware),
                'ui': asdict(self.ui),
                'version': '1.0',
                'last_updated': time.time()
            }
            
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)
            
            print(f"💾 Configuración guardada en {self.config_file}")
            return True
            
        except Exception as e:
            print(f"❌ Error guardando configuración: {e}")
            return False
    
    def get_pygame_display_mode(self) -> tuple:
        """Retorna el modo de pantalla para pygame"""
        if self.display.fullscreen:
            import pygame
            return (0, 0), pygame.FULLSCREEN
        else:
            return (self.display.window_width, self.display.window_height), 0
    
    def get_color_palette(self) -> Dict[str, tuple]:
        """Retorna la paleta de colores completa"""
        return {
            'background': self.ui.background_color,
            'game_bg': self.ui.game_background_color,
            'stats_bg': self.ui.stats_background_color,
            'text_primary': self.ui.text_primary_color,
            'text_secondary': self.ui.text_secondary_color,
            'accent': self.ui.accent_color,
            'warning': self.ui.warning_color,
            'danger': self.ui.danger_color,
            'snake': self.ui.snake_color,
            'snake_head': self.ui.snake_head_color,
            'food': self.ui.food_color,
            'grid_line': (40, 40, 50),
            'progress_bg': self.ui.graph_background_color,
            'progress_fill': self.ui.progress_fill_color
        }
    
    def adapt_for_raspberry_pi(self):
        """Adapta la configuración específicamente para Raspberry Pi"""
        print("🍓 Adaptando configuración para Raspberry Pi...")
        
        # Reducir carga de procesamiento
        self.display.target_fps = 25
        self.display.game_size = 350
        self.training.population_size = 30
        self.training.games_per_genome = 1
        self.training.max_game_steps = 300
        
        # Optimizar para pantalla pequeña si es necesario
        try:
            import pygame
            pygame.init()
            info = pygame.display.Info()
            
            if info.current_w < 1024:
                print(f"   Pantalla pequeña detectada: {info.current_w}x{info.current_h}")
                self.display.window_width = min(info.current_w - 50, 800)
                self.display.window_height = min(info.current_h - 50, 600)
                self.display.game_size = min(300, self.display.window_height - 150)
            
        except:
            pass
        
        # Habilitar optimizaciones de hardware
        self.hardware.check_temperature = True
        self.hardware.enable_cooling_breaks = True
        self.hardware.gc_frequency = 50
        
        print("✅ Configuración adaptada para Raspberry Pi")
    
    def validate_config(self) -> bool:
        """Valida que la configuración sea coherente"""
        issues = []
        
        # Validar dimensiones de pantalla
        if self.display.game_size > min(self.display.window_width, self.display.window_height) - 100:
            issues.append("Tamaño de juego demasiado grande para la ventana")
        
        # Validar configuración de entrenamiento
        if self.training.population_size < 10:
            issues.append("Población muy pequeña para evolución efectiva")
        
        if self.training.mutation_rate > 1.0 or self.training.mutation_rate < 0.0:
            issues.append("Tasa de mutación debe estar entre 0.0 y 1.0")
        
        # Validar GPIO pins
        if self.hardware.button_pin == self.hardware.led_pin:
            issues.append("Pin del botón y LED no pueden ser el mismo")
        
        if issues:
            print("⚠️  Problemas en la configuración:")
            for issue in issues:
                print(f"   - {issue}")
            return False
        
        return True
    
    def create_sample_config(self):
        """Crea un archivo de configuración de ejemplo"""
        sample_file = "frame_config_sample.json"
        
        # Crear configuración de ejemplo con comentarios
        sample_data = {
            "_comment": "Configuración del Cuadro Evolutivo Snake AI",
            "_version": "1.0",
            "_description": {
                "display": "Configuración de pantalla y visualización",
                "training": "Parámetros del algoritmo genético",
                "hardware": "Configuración específica de Raspberry Pi",
                "ui": "Colores y fuentes de la interfaz"
            },
            
            "display": asdict(self.display),
            "training": asdict(self.training),
            "hardware": asdict(self.hardware),
            "ui": asdict(self.ui)
        }
        
        try:
            with open(sample_file, 'w', encoding='utf-8') as f:
                json.dump(sample_data, f, indent=2, ensure_ascii=False)
            
            print(f"📝 Configuración de ejemplo creada: {sample_file}")
            print("   Edita este archivo y renómbralo a 'frame_config.json' para usar")
            
        except Exception as e:
            print(f"❌ Error creando configuración de ejemplo: {e}")

def main():
    """Prueba la configuración"""
    print("🔧 Probando configuración del cuadro evolutivo...")
    
    config = FrameConfig()
    
    # Crear ejemplo si no existe configuración
    if not os.path.exists(config.config_file):
        config.create_sample_config()
    
    # Validar configuración
    if config.validate_config():
        print("✅ Configuración válida")
    else:
        print("❌ Configuración inválida")
    
    # Mostrar configuración actual
    print("\n📊 Configuración actual:")
    print(f"   Pantalla: {config.display.window_width}x{config.display.window_height}")
    print(f"   Juego: {config.display.game_size}x{config.display.game_size}")
    print(f"   Población: {config.training.population_size}")
    print(f"   FPS objetivo: {config.display.target_fps}")
    print(f"   Botón GPIO: Pin {config.hardware.button_pin}")
    
    # Guardar configuración actualizada
    config.save_config()

if __name__ == "__main__":
    import time
    main()