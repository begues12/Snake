#!/usr/bin/env python3
"""
🖼️ Snake AI - Cuadro Evolutivo Perpetuo 🖼️
==========================================

Cuadro digital que funciona como una obra de arte evolutiva.
La IA de Snake evoluciona constantemente, mostrando estadísticas
en tiempo real y respondiendo a un botón físico.

Diseñado para funcionar 24/7 en Raspberry Pi como un cuadro digital.

Autor: GitHub Copilot
Versión: 1.0
"""

import pygame
import time
import threading
import signal
import sys
import os
from datetime import datetime, timedelta

# Importar módulos del proyecto
from multi_species_trainer import MultiSpeciesTrainer
from multi_species_game import MultiSpeciesGame, MultiSpeciesGameConfig
from frame_config import FrameConfig
from neural_network import create_multi_species_ai

# Intentar importar GPIO para Raspberry Pi
try:
    import RPi.GPIO as GPIO
    HAS_GPIO = True
except ImportError:
    HAS_GPIO = False

class PerpetualMultiSpeciesFrame:
    """Cuadro perpetuo multi-especie con colores de fantasmas de Pac-Man"""
    
    def __init__(self):
        # Configuración
        self.config = MultiSpeciesGameConfig()
        
        # Pygame setup
        pygame.init()
        self.WINDOW_WIDTH = 1200
        self.WINDOW_HEIGHT = 800
        self.screen = pygame.display.set_mode((self.WINDOW_WIDTH, self.WINDOW_HEIGHT))
        pygame.display.set_caption("🖼️ Snake AI - Cuadro Multi-Especie Perpetuo 🎨")
        self.clock = pygame.time.Clock()
        
        # Colores de fantasmas de Pac-Man
        self.colors = {
            'background': (20, 20, 30),
            'grid': (40, 40, 50),
            'food': (255, 255, 100),
            'text': (255, 255, 255),
            'text_secondary': (180, 180, 180),
            'accent': (100, 200, 255),
            'success': (100, 255, 100),
            'warning': (255, 200, 100),
            'danger': (255, 100, 100),
            # Colores de fantasmas de Pac-Man
            'blinky': (255, 0, 0),      # Rojo (Blinky)
            'pinky': (255, 184, 255),   # Rosa (Pinky)  
            'inky': (0, 255, 255),      # Cyan (Inky)
            'clyde': (255, 184, 82)     # Naranja (Clyde)
        }
        
        # Mapeo de especies a colores
        self.species_colors = {
            'Roja': self.colors['blinky'],
            'Azul': self.colors['inky'], 
            'Verde': self.colors['success'],  # Verde para que se vea bien
            'Amarilla': self.colors['clyde']
        }
        
        # Fuentes
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_small = pygame.font.Font(None, 24)
        
        # Trainer multi-especie
        self.trainer = None
        self.demo_game = None
        self.running = True
        
        # Control de estado perpetuo
        self.perpetual_mode = True
        self.auto_restart_training = True
        self.max_idle_time = 300  # 5 minutos sin actividad para auto-iniciar
        self.last_activity_time = time.time()
        
        # GPIO para botón físico
        self.gpio_initialized = False
        self.button_pin = 18  # Pin GPIO por defecto
        self.led_pin = 16     # Pin LED por defecto
        
        # Estadísticas extendidas para el cuadro
        self.session_stats = {
            'session_start': datetime.now(),
            'total_uptime': timedelta(),
            'button_presses': 0,
            'auto_restarts': 0,
            'generations_today': 0,
            'best_fitness_today': 0.0,
            'cooling_breaks': 0
        }
        
        # Monitoreo de sistema
        self.temperature_checks = 0
        self.last_temperature_check = 0
        self.cooling_break_active = False
        
        # Configurar GPIO si está disponible
        if HAS_GPIO:
            self.setup_gpio()
        
        # Configurar manejadores de señales para salida limpia
        signal.signal(signal.SIGTERM, self.signal_handler)
        signal.signal(signal.SIGINT, self.signal_handler)
        
        # Control de estado perpetuo
        self.perpetual_mode = True
        self.auto_restart_training = True
        self.max_idle_time = 300  # 5 minutos sin actividad para auto-iniciar
        self.last_activity_time = time.time()
        
        # Estado del entrenamiento
        self.training_active = False
        self.training_paused = False
        self.current_generation = 0
        
        # GPIO para botón físico
        self.gpio_initialized = False
        self.button_pin = 18  # Pin por defecto
        self.led_pin = 16
        self.button_pressed = False
        
        # Estadísticas extendidas para el cuadro
        self.session_stats = {
            'session_start': datetime.now(),
            'total_uptime': timedelta(),
            'button_presses': 0,
            'auto_restarts': 0,
            'generations_today': 0,
            'best_fitness_today': 0.0,
            'cooling_breaks': 0
        }
        
        # Monitoreo de sistema
        self.temperature_checks = 0
        self.last_temperature_check = 0
        self.cooling_break_active = False
        self.last_save_time = time.time()
        
        # Configurar GPIO si está disponible
        if HAS_GPIO:
            self.setup_gpio()
        
        # Configurar manejadores de señales para salida limpia
        signal.signal(signal.SIGTERM, self.signal_handler)
        signal.signal(signal.SIGINT, self.signal_handler)
        
        print("🖼️✨ Cuadro Multi-Especie Perpetuo iniciado")
        print(f"   - Modo perpetuo: {'✅' if self.perpetual_mode else '❌'}")
        print(f"   - GPIO disponible: {'✅' if HAS_GPIO else '❌'}")
        print(f"   - Auto-reinicio: {'✅' if self.auto_restart_training else '❌'}")
        print(f"   - Sistema multi-especie: ✅ (4 especies tipo fantasmas Pac-Man)")
        print(f"   - Colores: 🔴 Blinky, 💗 Pinky, 🔵 Inky, 🟠 Clyde")
    
    def setup_gpio(self):
        """Configura los pines GPIO para el botón físico"""
        try:
            GPIO.setwarnings(False)
            GPIO.setmode(GPIO.BCM)
            
            # Configurar botón con pull-up interno
            GPIO.setup(self.button_pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            
            # Configurar LED indicador
            if self.led_pin:
                GPIO.setup(self.led_pin, GPIO.OUT)
                GPIO.output(self.led_pin, GPIO.LOW)
            
            # Configurar interrupción para el botón
            GPIO.add_event_detect(
                self.button_pin,
                GPIO.FALLING,  # Detectar cuando se presiona (HIGH -> LOW)
                callback=self.gpio_button_callback,
                bouncetime=300  # 300ms debounce
            )
            
            self.gpio_initialized = True
            print(f"🔘 GPIO configurado - Botón: Pin {self.button_pin}, LED: Pin {self.led_pin}")
            
            # Test inicial del LED
            self.blink_led(2, 0.2)
            
        except Exception as e:
            print(f"⚠️  Error configurando GPIO: {e}")
            self.gpio_initialized = False
    
    def gpio_button_callback(self, channel):
        """Callback para el botón físico"""
        try:
            # Verificar que realmente se presionó (debounce adicional)
            time.sleep(0.05)
            if GPIO.input(self.button_pin) == GPIO.LOW:
                self.handle_button_press()
                self.session_stats['button_presses'] += 1
                self.last_activity_time = time.time()
                
                print(f"🔘 Botón físico presionado (#{self.session_stats['button_presses']})")
                
                # Feedback visual
                self.blink_led(1, 0.1)
        
        except Exception as e:
            print(f"❌ Error en callback GPIO: {e}")
    
    def set_led(self, state: bool):
        """Controla el LED indicador"""
        if self.gpio_initialized and self.led_pin:
            try:
                GPIO.output(self.led_pin, GPIO.HIGH if state else GPIO.LOW)
            except:
                pass
    
    def blink_led(self, times: int = 3, duration: float = 0.2):
        """Hace parpadear el LED"""
        def blink():
            for _ in range(times):
                self.set_led(True)
                time.sleep(duration)
                self.set_led(False)
                time.sleep(duration)
        
        if self.gpio_initialized:
            threading.Thread(target=blink, daemon=True).start()
    
    def update_led_status(self):
        """Actualiza el LED según el estado actual"""
        if not self.gpio_initialized:
            return
        
        if self.cooling_break_active:
            # LED parpadeante rápido durante cooling break
            self.set_led(int(time.time() * 4) % 2 == 0)
        elif not self.training_active:
            # LED apagado si no hay entrenamiento
            self.set_led(False)
        elif self.training_paused:
            # LED parpadeante lento si está pausado
            self.set_led(int(time.time()) % 2 == 0)
        else:
            # LED encendido constante durante entrenamiento
            self.set_led(True)
    
    def check_system_temperature(self):
        """Verifica la temperatura del sistema"""
        if not self.config.hardware.check_temperature:
            return True
        
        try:
            # Leer temperatura de la CPU en Raspberry Pi
            with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                temp_str = f.read().strip()
                temp_celsius = int(temp_str) / 1000.0
            
            self.temperature_checks += 1
            
            if temp_celsius > self.config.hardware.max_temperature:
                print(f"🌡️  Temperatura alta: {temp_celsius:.1f}°C - Activando cooling break")
                return False
            
            if self.temperature_checks % 60 == 0:  # Log cada minuto
                print(f"🌡️  Temperatura: {temp_celsius:.1f}°C")
            
            return True
            
        except Exception as e:
            if self.temperature_checks % 300 == 0:  # Log error cada 5 minutos
                print(f"⚠️  No se pudo leer temperatura: {e}")
            return True
    
    def cooling_break(self):
        """Pausa temporal para enfriamiento"""
        if not self.config.hardware.enable_cooling_breaks:
            return
        
        self.cooling_break_active = True
        self.session_stats['cooling_breaks'] += 1
        
        # Pausar entrenamiento temporalmente
        was_training = self.training_active
        if was_training:
            self.training_paused = True
        
        print(f"❄️  Cooling break iniciado ({self.config.hardware.cooling_break_duration}s)")
        
        # Esperar con LED parpadeante
        for i in range(self.config.hardware.cooling_break_duration):
            time.sleep(1)
            if not self.perpetual_mode:  # Salir si se desactiva modo perpetuo
                break
        
        # Reanudar entrenamiento
        if was_training and self.perpetual_mode:
            self.training_paused = False
        
        self.cooling_break_active = False
        print("❄️  Cooling break terminado")
    
    def auto_start_if_idle(self):
        """Inicia automáticamente el entrenamiento si está inactivo mucho tiempo"""
        if not self.auto_restart_training:
            return
        
        current_time = time.time()
        idle_time = current_time - self.last_activity_time
        
        if (idle_time > self.max_idle_time and 
            not self.training_active and 
            not self.cooling_break_active):
            
            print(f"⏰ Auto-iniciando entrenamiento después de {idle_time:.0f}s de inactividad")
            self.start_training()
            self.session_stats['auto_restarts'] += 1
            self.last_activity_time = current_time
    
    def update_session_stats(self):
        """Actualiza estadísticas de la sesión"""
        self.session_stats['total_uptime'] = datetime.now() - self.session_stats['session_start']
        
        if self.current_generation > self.session_stats['generations_today']:
            self.session_stats['generations_today'] = self.current_generation
        
        # Encontrar la mejor fitness entre todas las especies
        if self.trainer and hasattr(self.trainer, 'generation_stats'):
            best_fitness = 0.0
            for species_stats in self.trainer.generation_stats.values():
                if species_stats.get('best_fitness', 0) > best_fitness:
                    best_fitness = species_stats.get('best_fitness', 0)
            
            if best_fitness > self.session_stats['best_fitness_today']:
                self.session_stats['best_fitness_today'] = best_fitness
    
    def draw_perpetual_info(self):
        """Dibuja información específica del modo perpetuo"""
        # Información en la esquina inferior derecha
        info_x = self.WINDOW_WIDTH - 200
        info_y = self.WINDOW_HEIGHT - 100
        
        perpetual_info = [
            f"🖼️ Modo Perpetuo",
            f"⏱️ Uptime: {str(self.session_stats['total_uptime']).split('.')[0]}",
            f"🔘 Botón: {self.session_stats['button_presses']} veces",
            f"🔄 Auto-starts: {self.session_stats['auto_restarts']}",
        ]
        
        if self.cooling_break_active:
            perpetual_info.insert(1, "❄️ COOLING BREAK")
        
        for i, info in enumerate(perpetual_info):
            color = self.colors['warning'] if 'COOLING' in info else self.colors['text_secondary']
            info_surface = self.font_small.render(info, True, color)
            self.screen.blit(info_surface, (info_x, info_y + i * 20))
        
        # Mostrar temperatura si está disponible
        if self.temperature_checks > 0:
            try:
                with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                    temp = int(f.read().strip()) / 1000.0
                
                temp_color = self.colors['danger'] if temp > 70 else self.colors['accent']
                temp_text = f"🌡️ {temp:.1f}°C"
                temp_surface = self.font_small.render(temp_text, True, temp_color)
                self.screen.blit(temp_surface, (info_x, info_y - 25))
            except:
                pass
    
    def start_training(self):
        """Inicia el entrenamiento multi-especie"""
        if not self.training_active:
            print("🚀 Iniciando entrenamiento multi-especie...")
            self.trainer = MultiSpeciesTrainer(self.config)
            self.training_active = True
            self.training_paused = False
            
            # Crear juego demo para visualización
            self.demo_game = MultiSpeciesGame(self.config, headless=False)
            # Agregar serpientes demo de cada especie
            for i, species in enumerate(self.config.SPECIES):
                ai = create_multi_species_ai()
                self.demo_game.add_snake(i, ai.get_genome())
    
    def pause_training(self):
        """Pausa/reanuda el entrenamiento"""
        if self.training_active:
            self.training_paused = not self.training_paused
            status = "pausado" if self.training_paused else "reanudado"
            print(f"⏸️ Entrenamiento {status}")
    
    def stop_training(self):
        """Detiene el entrenamiento"""
        if self.training_active:
            print("⏹️ Deteniendo entrenamiento...")
            self.training_active = False
            self.training_paused = False
            if self.demo_game:
                self.demo_game.close()
                self.demo_game = None
    
    def reset_training(self):
        """Reinicia el entrenamiento desde cero"""
        print("🔄 Reiniciando entrenamiento...")
        self.stop_training()
        time.sleep(1)
        self.start_training()
    
    def handle_button_press(self):
        """Maneja la presión del botón físico o espaciador"""
        self.button_pressed = True
        
        if not self.training_active:
            self.start_training()
        else:
            self.pause_training()
    
    def train_one_generation(self):
        """Entrena una generación completa (espera a que todas mueran)"""
        if not self.trainer or not self.training_active or self.training_paused:
            return
        
        try:
            print(f"\n🏟️ === GENERACIÓN {self.current_generation + 1} - BATALLA MULTI-ESPECIE ===")
            
            # Ejecutar evaluación completa de la generación
            species_fitness = self.trainer.evaluate_generation(self.current_generation)
            
            # Evolucionar todas las especies
            self.trainer.evolve_species(species_fitness)
            
            # Mostrar estadísticas
            self.trainer.print_generation_stats(self.current_generation)
            
            self.current_generation += 1
            self.session_stats['generations_today'] = self.current_generation
            
            # Guardar progreso cada 10 generaciones
            if self.current_generation % 10 == 0:
                self.save_session()
            
        except Exception as e:
            print(f"❌ Error en entrenamiento: {e}")
            import traceback
            traceback.print_exc()
    
    def update_demo_game(self):
        """Actualiza el juego de demostración"""
        if not self.demo_game:
            return
        
        try:
            # Crear un juego visual con las mejores IAs de cada especie
            if self.trainer and hasattr(self.trainer, 'genetic_algorithms'):
                # Reiniciar juego demo con nuevas IAs
                self.demo_game.close()
                self.demo_game = MultiSpeciesGame(self.config, headless=False)
                
                # Agregar la mejor IA de cada especie
                for i, species in enumerate(self.config.SPECIES):
                    species_name = species.name
                    if species_name in self.trainer.genetic_algorithms:
                        best_genome = self.trainer.genetic_algorithms[species_name].get_best_individual()
                        self.demo_game.add_snake(i, best_genome)
                
        except Exception as e:
            print(f"⚠️ Error actualizando demo: {e}")
    
    def draw_game(self):
        """Dibuja el juego multi-especie"""
        if not self.demo_game:
            # Mostrar mensaje de espera
            no_game_text = self.font_large.render("🎮 Presiona ESPACIO para iniciar", True, self.colors['text'])
            text_rect = no_game_text.get_rect(center=(self.WINDOW_WIDTH // 3, self.WINDOW_HEIGHT // 2))
            self.screen.blit(no_game_text, text_rect)
            return
        
        # Área del juego (lado izquierdo)
        game_area_width = self.WINDOW_WIDTH * 2 // 3
        game_area_height = self.WINDOW_HEIGHT
        
        # Calcular tamaño de celda
        cell_width = game_area_width // self.config.GRID_WIDTH
        cell_height = game_area_height // self.config.GRID_HEIGHT
        cell_size = min(cell_width, cell_height)
        
        # Centrar el grid
        grid_width = cell_size * self.config.GRID_WIDTH
        grid_height = cell_size * self.config.GRID_HEIGHT
        offset_x = (game_area_width - grid_width) // 2
        offset_y = (game_area_height - grid_height) // 2
        
        # Dibujar grid
        for x in range(self.config.GRID_WIDTH + 1):
            start_pos = (offset_x + x * cell_size, offset_y)
            end_pos = (offset_x + x * cell_size, offset_y + grid_height)
            pygame.draw.line(self.screen, self.colors['grid'], start_pos, end_pos, 1)
        
        for y in range(self.config.GRID_HEIGHT + 1):
            start_pos = (offset_x, offset_y + y * cell_size)
            end_pos = (offset_x + grid_width, offset_y + y * cell_size)
            pygame.draw.line(self.screen, self.colors['grid'], start_pos, end_pos, 1)
        
        # Dibujar comidas
        for food_pos in self.demo_game.food_positions:
            food_x, food_y = food_pos
            rect = pygame.Rect(
                offset_x + food_x * cell_size + 2,
                offset_y + food_y * cell_size + 2,
                cell_size - 4,
                cell_size - 4
            )
            pygame.draw.ellipse(self.screen, self.colors['food'], rect)
        
        # Dibujar serpientes con colores de fantasmas
        for snake in self.demo_game.snakes:
            if not snake.is_alive:
                continue
            
            species_name = self.config.SPECIES[snake.species_id].name
            snake_color = self.species_colors[species_name]
            
            # Dibujar cuerpo
            for i, (snake_x, snake_y) in enumerate(snake.snake):
                rect = pygame.Rect(
                    offset_x + snake_x * cell_size + 1,
                    offset_y + snake_y * cell_size + 1,
                    cell_size - 2,
                    cell_size - 2
                )
                
                # Cabeza más brillante
                if i == 0:
                    # Hacer la cabeza más brillante
                    bright_color = tuple(min(255, c + 50) for c in snake_color)
                    pygame.draw.rect(self.screen, bright_color, rect)
                    # Agregar ojos
                    eye_size = max(2, cell_size // 8)
                    eye1_pos = (rect.centerx - cell_size // 4, rect.centery - cell_size // 6)
                    eye2_pos = (rect.centerx + cell_size // 4, rect.centery - cell_size // 6)
                    pygame.draw.circle(self.screen, (255, 255, 255), eye1_pos, eye_size)
                    pygame.draw.circle(self.screen, (255, 255, 255), eye2_pos, eye_size)
                    pygame.draw.circle(self.screen, (0, 0, 0), eye1_pos, eye_size - 1)
                    pygame.draw.circle(self.screen, (0, 0, 0), eye2_pos, eye_size - 1)
                else:
                    pygame.draw.rect(self.screen, snake_color, rect)
    
    def draw_stats_panel(self):
        """Dibuja el panel de estadísticas multi-especie"""
        # Panel lateral derecho
        panel_x = self.WINDOW_WIDTH * 2 // 3 + 20
        panel_width = self.WINDOW_WIDTH // 3 - 40
        
        # Título
        title = self.font_large.render("🏆 MULTI-ESPECIE", True, self.colors['accent'])
        self.screen.blit(title, (panel_x, 20))
        
        # Generación actual
        gen_text = self.font_medium.render(f"Generación: {self.current_generation}", True, self.colors['text'])
        self.screen.blit(gen_text, (panel_x, 70))
        
        # Estado del entrenamiento
        if self.training_active and not self.training_paused:
            status = "🔄 ENTRENANDO"
            status_color = self.colors['success']
        elif self.training_paused:
            status = "⏸️ PAUSADO"
            status_color = self.colors['warning']
        else:
            status = "⏹️ DETENIDO"
            status_color = self.colors['danger']
        
        status_text = self.font_medium.render(status, True, status_color)
        self.screen.blit(status_text, (panel_x, 100))
        
        # Estadísticas por especie
        y_offset = 150
        if self.trainer and hasattr(self.trainer, 'generation_stats'):
            for i, species in enumerate(self.config.SPECIES):
                species_name = species.name
                species_color = self.species_colors[species_name]
                
                # Nombre de la especie con color
                name_text = self.font_medium.render(f"● {species_name}", True, species_color)
                self.screen.blit(name_text, (panel_x, y_offset))
                
                # Estadísticas si están disponibles
                if species_name in self.trainer.generation_stats:
                    stats = self.trainer.generation_stats[species_name]
                    
                    stats_lines = [
                        f"Fitness: {stats.get('best_fitness', 0):.1f}",
                        f"Comidas: {stats.get('foods_eaten', 0)}",
                        f"Kills: {stats.get('kills', 0)}",
                        f"Vivas: {stats.get('alive', 0)}"
                    ]
                    
                    for j, stat_line in enumerate(stats_lines):
                        stat_text = self.font_small.render(stat_line, True, self.colors['text_secondary'])
                        self.screen.blit(stat_text, (panel_x + 20, y_offset + 25 + j * 15))
                
                y_offset += 120
    
    def save_session(self):
        """Guarda el estado de la sesión"""
        try:
            if self.trainer:
                # Crear directorio si no existe
                os.makedirs("saves", exist_ok=True)
                
                # Guardar cada algoritmo genético
                for species_name, ga in self.trainer.genetic_algorithms.items():
                    filename = f"saves/multi_species_{species_name.lower()}_gen_{self.current_generation}.pkl"
                    ga.save_population(filename)
                
                print(f"💾 Sesión guardada (Generación {self.current_generation})")
                
        except Exception as e:
            print(f"❌ Error guardando sesión: {e}")
    
    def signal_handler(self, signum, frame):
        """Maneja señales del sistema para salida limpia"""
        print(f"\n🛑 Señal {signum} recibida - Iniciando salida limpia...")
        self.perpetual_mode = False
        self.running = False
    
    def run_perpetual(self):
        """Bucle principal perpetuo multi-especie"""
        print("🚀 Iniciando modo perpetuo multi-especie...")
        
        last_temperature_check = 0
        last_session_update = 0
        last_led_update = 0
        
        # Auto-iniciar si está configurado
        if self.auto_restart_training:
            threading.Timer(5.0, self.start_training).start()
        
        while self.perpetual_mode and self.running:
            current_time = time.time()
            
            try:
                # Procesar eventos pygame
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        if not self.perpetual_mode:  # Solo salir si no es perpetuo
                            self.running = False
                    elif event.type == pygame.KEYDOWN:
                        self.last_activity_time = current_time
                        
                        if event.key == pygame.K_SPACE:
                            self.handle_button_press()
                        elif event.key == pygame.K_q:
                            print("👋 Salida solicitada por teclado")
                            self.perpetual_mode = False
                            self.running = False
                        elif event.key == pygame.K_r:
                            self.reset_training()
                        elif event.key == pygame.K_s:
                            self.save_session()
                        elif event.key == pygame.K_p:
                            # Toggle modo perpetuo
                            self.perpetual_mode = not self.perpetual_mode
                            print(f"🔄 Modo perpetuo: {'✅' if self.perpetual_mode else '❌'}")
                    elif event.type == pygame.KEYUP:
                        if event.key == pygame.K_SPACE:
                            self.button_pressed = False
                
                # Verificar temperatura cada 30 segundos (solo en Raspberry Pi)
                if current_time - last_temperature_check > 30:
                    try:
                        if not self.check_system_temperature():
                            self.cooling_break()
                    except:
                        pass  # No es crítico si no se puede leer temperatura
                    last_temperature_check = current_time
                
                # Actualizar LED cada segundo
                if current_time - last_led_update > 1.0:
                    self.update_led_status()
                    last_led_update = current_time
                
                # Actualizar estadísticas de sesión cada 10 segundos
                if current_time - last_session_update > 10:
                    self.update_session_stats()
                    last_session_update = current_time
                
                # Auto-iniciar si está inactivo
                try:
                    self.auto_start_if_idle()
                except:
                    pass  # No crítico
                
                # Entrenamiento multi-especie (solo si no está en cooling break)
                if (self.training_active and not self.training_paused and 
                    not self.cooling_break_active):
                    # Entrenar en hilo separado para no bloquear UI
                    if not hasattr(self, '_training_thread') or not self._training_thread.is_alive():
                        self._training_thread = threading.Thread(target=self.train_one_generation)
                        self._training_thread.daemon = True
                        self._training_thread.start()
                
                # Actualizar juego demo cada 5 segundos
                if (self.demo_game and self.trainer and 
                    not self.cooling_break_active and
                    int(current_time) % 5 == 0):
                    self.update_demo_game()
                
                # Renderizado
                self.screen.fill(self.colors['background'])
                self.draw_game()
                self.draw_stats_panel()
                self.draw_perpetual_info()
                
                # FPS counter
                fps = self.clock.get_fps()
                fps_text = self.font_small.render(f"FPS: {fps:.0f}", True, self.colors['text_secondary'])
                self.screen.blit(fps_text, (10, self.WINDOW_HEIGHT - 20))
                
                pygame.display.flip()
                self.clock.tick(60)  # 60 FPS
                
                # Guardado automático cada 5 minutos
                if current_time - self.last_save_time > 300:
                    self.save_session()
                    self.last_save_time = current_time
            
            except Exception as e:
                print(f"❌ Error en bucle principal: {e}")
                import traceback
                traceback.print_exc()
                time.sleep(1)  # Pausa para evitar spam de errores
        
        # Limpieza al salir
        print("🛑 Saliendo del modo perpetuo...")
        self.cleanup()
    
    def auto_start_if_idle(self):
        """Inicia automáticamente el entrenamiento si está inactivo mucho tiempo"""
        if not self.auto_restart_training:
            return
        
        current_time = time.time()
        idle_time = current_time - self.last_activity_time
        
        if (idle_time > self.max_idle_time and 
            not self.training_active and 
            not self.cooling_break_active):
            
            print(f"⏰ Auto-iniciando entrenamiento después de {idle_time:.0f}s de inactividad")
            self.start_training()
            self.session_stats['auto_restarts'] += 1
            self.last_activity_time = current_time
    
    def check_system_temperature(self):
        """Verifica la temperatura del sistema"""
        try:
            # Leer temperatura de la CPU en Raspberry Pi
            with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                temp_str = f.read().strip()
                temp_celsius = int(temp_str) / 1000.0
            
            self.temperature_checks += 1
            
            if temp_celsius > 75.0:  # Umbral de temperatura
                print(f"🌡️  Temperatura alta: {temp_celsius:.1f}°C - Activando cooling break")
                return False
            
            return True
            
        except Exception:
            return True  # Si no se puede leer, asumir que está bien
    
    def cleanup(self):
        """Limpia recursos al salir"""
        print("🧹 Limpiando recursos...")
        
        # Detener entrenamiento
        self.stop_training()
        
        # Guardar sesión final
        self.save_session()
        
        # Limpiar GPIO
        if self.gpio_initialized:
            try:
                GPIO.cleanup()
                print("🔌 GPIO limpiado")
            except:
                pass
        
        # Cerrar juego
        if self.demo_game:
            self.demo_game.close()
        
        # Salir de pygame
        pygame.quit()
        print("👋 Recursos limpiados")

def main():
    """Función principal"""
    print("🖼️ Snake AI - Cuadro Evolutivo Perpetuo")
    print("=" * 45)
    print("🎨 Una obra de arte evolutiva interactiva")
    print("🧬 La IA evoluciona constantemente")
    print("🔄 Diseñado para funcionar 24/7")
    print()
    
    try:
        # Crear y ejecutar cuadro perpetuo multi-especie
        frame = PerpetualMultiSpeciesFrame()
        
        print("🎮 Controles disponibles:")
        print("   - Botón físico o ESPACIO: Iniciar/Pausar")
        print("   - R: Reiniciar entrenamiento")
        print("   - S: Guardar estado")
        print("   - P: Toggle modo perpetuo")
        print("   - Q: Salir")
        print()
        
        # Ejecutar en modo perpetuo
        frame.run_perpetual()
        
    except KeyboardInterrupt:
        print("\n🛑 Interrumpido por el usuario")
    except Exception as e:
        print(f"❌ Error fatal: {e}")
        import traceback
        traceback.print_exc()
    
    print("🎨 ¡Gracias por usar el Cuadro Evolutivo!")

if __name__ == "__main__":
    main()