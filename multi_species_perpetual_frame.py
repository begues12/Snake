#!/usr/bin/env python3
"""
🖼️ Snake AI - Cuadro Evolutivo Multi-Especie 🖼️
==============================================

Cuadro digital que muestra la evolución competitiva de 4 especies
de serpientes IA diferentes. Cada especie evoluciona independientemente
mientras compite contra las otras en tiempo real.

Diseñado para funcionar 24/7 en Raspberry Pi como un cuadro digital.
"""

import pygame
import time
import threading
import signal
import sys
import os
from datetime import datetime, timedelta
from typing import Dict, List

from multi_species_game import MultiSpeciesGame, MultiSpeciesGameConfig
from multi_species_trainer import MultiSpeciesTrainer
from neural_network import create_optimized_ai_for_raspberry_pi

# Intentar importar GPIO para Raspberry Pi
try:
    import RPi.GPIO as GPIO
    HAS_GPIO = True
except ImportError:
    HAS_GPIO = False

class MultiSpeciesPerpetualFrame:
    """Cuadro evolutivo perpetuo con múltiples especies compitiendo"""
    
    def __init__(self):
        # Configuración del sistema
        self.config = MultiSpeciesGameConfig()
        self.config.FPS = 8  # Más lento para mejor visualización
        
        # Inicializar pygame
        pygame.init()
        self.screen = pygame.display.set_mode((self.config.WINDOW_WIDTH, self.config.WINDOW_HEIGHT))
        pygame.display.set_caption("Snake AI - Batalla Evolutiva Multi-Especie")
        self.clock = pygame.time.Clock()
        
        # Fuentes
        self.font_large = pygame.font.Font(None, 28)
        self.font_medium = pygame.font.Font(None, 22)
        self.font_small = pygame.font.Font(None, 18)
        
        # Estado del sistema
        self.running = True
        self.perpetual_mode = True
        self.training_active = False
        self.demo_active = False
        
        # Componentes principales
        self.trainer = MultiSpeciesTrainer(self.config)
        self.demo_game = None
        self.current_generation = 0
        
        # Estado de la batalla actual
        self.current_battle_step = 0
        self.battle_history = []
        
        # Estadísticas de sesión
        self.session_start = datetime.now()
        self.total_battles = 0
        self.species_wins = {species.name: 0 for species in self.config.SPECIES}
        
        # GPIO setup
        self.gpio_initialized = False
        if HAS_GPIO:
            self.setup_gpio()
        
        print("🖼️✨ Cuadro Evolutivo Multi-Especie iniciado")
        print(f"   - {len(self.config.SPECIES)} especies compitiendo")
        print(f"   - Modo perpetuo: ✅")
        print(f"   - GPIO: {'✅' if HAS_GPIO else '❌'}")
    
    def setup_gpio(self):
        """Configura GPIO para control físico"""
        try:
            GPIO.setwarnings(False)
            GPIO.setmode(GPIO.BCM)
            
            # Botón para iniciar/pausar (Pin 18)
            GPIO.setup(18, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            GPIO.add_event_detect(18, GPIO.FALLING, callback=self.gpio_callback, bouncetime=300)
            
            # LED indicador (Pin 24)
            GPIO.setup(24, GPIO.OUT)
            GPIO.output(24, GPIO.LOW)
            
            self.gpio_initialized = True
            print("🔘 GPIO configurado correctamente")
            
        except Exception as e:
            print(f"⚠️  Error configurando GPIO: {e}")
    
    def gpio_callback(self, channel):
        """Callback para el botón físico"""
        if channel == 18:
            self.toggle_training()
            print("🔘 Botón físico presionado")
    
    def toggle_training(self):
        """Alterna entre entrenamiento y demostración"""
        if self.training_active:
            self.training_active = False
            self.demo_active = True
            print("🎮 Cambiando a modo demostración")
        else:
            self.training_active = True
            self.demo_active = False
            print("🧬 Iniciando entrenamiento")
    
    def start_new_battle(self):
        """Inicia una nueva batalla de demostración"""
        if self.demo_game:
            self.demo_game.close()
        
        self.demo_game = MultiSpeciesGame(self.config, headless=True)
        
        # Agregar mejor individuo de cada especie
        for species in self.config.SPECIES:
            species_name = species.name
            if species_name in self.trainer.best_genomes and self.trainer.best_genomes[species_name]:
                snake = self.demo_game.add_snake(
                    self.config.SPECIES.index(species),
                    self.trainer.best_genomes[species_name]
                )
        
        self.current_battle_step = 0
        print(f"⚔️ Nueva batalla iniciada - Generación {self.current_generation}")
    
    def update_demo_battle(self):
        """Actualiza la batalla de demostración"""
        if not self.demo_game:
            self.start_new_battle()
            return
        
        # Obtener acciones de todas las serpientes
        actions = {}
        
        for i, snake in enumerate(self.demo_game.snakes):
            if snake.is_alive:
                try:
                    from neural_network import create_multi_species_ai
                    ai = create_multi_species_ai()
                    ai.load_genome(snake.ai_genome)
                    state = snake.get_state(self.demo_game.food_positions, self.demo_game.snakes)
                    action = ai.get_action(state)
                    actions[i] = action
                except:
                    actions[i] = 0  # Acción segura por defecto
        
        # Ejecutar paso
        game_over = self.demo_game.step_all_snakes(actions)
        self.current_battle_step += 1
        
        # Verificar fin de batalla
        if game_over or self.current_battle_step > 1500:
            self.finish_battle()
    
    def finish_battle(self):
        """Finaliza la batalla actual y registra resultados"""
        if not self.demo_game:
            return
        
        # Determinar ganador
        alive_snakes = [s for s in self.demo_game.snakes if s.is_alive]
        
        if alive_snakes:
            winner_species = self.config.SPECIES[alive_snakes[0].species_id].name
            self.species_wins[winner_species] += 1
            print(f"🏆 Ganador: {winner_species}")
        
        self.total_battles += 1
        
        # Registrar estadísticas de la batalla
        battle_stats = {
            'generation': self.current_generation,
            'steps': self.current_battle_step,
            'winner': winner_species if alive_snakes else 'Empate',
            'species_performance': {}
        }
        
        for snake in self.demo_game.snakes:
            species_name = self.config.SPECIES[snake.species_id].name
            battle_stats['species_performance'][species_name] = {
                'fitness': snake.get_fitness(),
                'foods_eaten': snake.foods_eaten,
                'kills': snake.kills,
                'survived': snake.is_alive
            }
        
        self.battle_history.append(battle_stats)
        
        # Mantener solo las últimas 20 batallas
        if len(self.battle_history) > 20:
            self.battle_history.pop(0)
        
        # Iniciar nueva batalla después de una pausa
        time.sleep(2)
        self.start_new_battle()
    
    def run_training_step(self):
        """Ejecuta un paso de entrenamiento"""
        if not self.training_active:
            return
        
        try:
            # Entrenar una generación en hilo separado para no bloquear UI
            if not hasattr(self, '_training_thread') or not self._training_thread.is_alive():
                self._training_thread = threading.Thread(target=self._train_generation)
                self._training_thread.daemon = True
                self._training_thread.start()
        
        except Exception as e:
            print(f"❌ Error en entrenamiento: {e}")
    
    def _train_generation(self):
        """Entrena una generación completa"""
        try:
            print(f"🧬 Entrenando generación {self.current_generation}")
            
            # Evaluar generación
            species_fitness = self.trainer.evaluate_generation(self.current_generation)
            
            # Evolucionar especies
            self.trainer.evolve_species(species_fitness)
            
            self.current_generation += 1
            
            print(f"✅ Generación {self.current_generation - 1} completada")
            
        except Exception as e:
            print(f"❌ Error entrenando generación: {e}")
    
    def render_frame(self):
        """Renderiza el frame principal"""
        self.screen.fill(self.config.BLACK)
        
        if self.demo_active and self.demo_game:
            self.render_battle()
        else:
            self.render_training_screen()
        
        self.render_ui()
        pygame.display.flip()
    
    def render_battle(self):
        """Renderiza la batalla actual"""
        if not self.demo_game:
            return
        
        # Renderizar el juego
        # Dibujar comida
        for food_pos in self.demo_game.food_positions:
            x, y = food_pos
            rect = pygame.Rect(x * self.config.GRID_SIZE, y * self.config.GRID_SIZE,
                             self.config.GRID_SIZE, self.config.GRID_SIZE)
            pygame.draw.rect(self.screen, self.config.RED, rect)
        
        # Dibujar serpientes
        for snake in self.demo_game.snakes:
            if snake.is_alive and snake.snake:
                species_config = snake.species_config
                
                for i, segment in enumerate(snake.snake):
                    x, y = segment
                    rect = pygame.Rect(x * self.config.GRID_SIZE, y * self.config.GRID_SIZE,
                                     self.config.GRID_SIZE, self.config.GRID_SIZE)
                    
                    color = species_config.secondary_color if i == 0 else species_config.color
                    pygame.draw.rect(self.screen, color, rect)
                    pygame.draw.rect(self.screen, self.config.WHITE, rect, 1)
    
    def render_training_screen(self):
        """Renderiza la pantalla de entrenamiento"""
        # Fondo con información de entrenamiento
        training_text = f"🧬 ENTRENANDO GENERACIÓN {self.current_generation}"
        text_surface = self.font_large.render(training_text, True, self.config.WHITE)
        text_rect = text_surface.get_rect(center=(self.config.WINDOW_WIDTH//2, self.config.WINDOW_HEIGHT//2))
        self.screen.blit(text_surface, text_rect)
        
        # Información de especies
        y_offset = text_rect.bottom + 40
        for species in self.config.SPECIES:
            species_name = species.name
            if species_name in self.trainer.generation_stats:
                stats = self.trainer.generation_stats[species_name]
                info_text = f"{species_name}: Gen {stats['generation']}, Fitness {stats['best_fitness']:.1f}"
                info_surface = self.font_medium.render(info_text, True, species.secondary_color)
                info_rect = info_surface.get_rect(center=(self.config.WINDOW_WIDTH//2, y_offset))
                self.screen.blit(info_surface, info_rect)
                y_offset += 30
    
    def render_ui(self):
        """Renderiza la interfaz de usuario"""
        # Panel de información en la parte superior
        panel_height = 120
        panel_rect = pygame.Rect(0, 0, self.config.WINDOW_WIDTH, panel_height)
        pygame.draw.rect(self.screen, (20, 20, 20), panel_rect)
        pygame.draw.rect(self.screen, self.config.WHITE, panel_rect, 2)
        
        # Título
        title = "🐍 BATALLA EVOLUTIVA MULTI-ESPECIE 🐍"
        title_surface = self.font_medium.render(title, True, self.config.WHITE)
        title_rect = title_surface.get_rect(center=(self.config.WINDOW_WIDTH//2, 15))
        self.screen.blit(title_surface, title_rect)
        
        # Estadísticas por especie
        y_base = 35
        x_positions = [120, 320, 520, 720]
        
        for i, species in enumerate(self.config.SPECIES):
            if i < len(x_positions):
                species_name = species.name
                x_pos = x_positions[i]
                
                # Nombre de la especie
                name_surface = self.font_small.render(species_name, True, species.secondary_color)
                name_rect = name_surface.get_rect(center=(x_pos, y_base))
                self.screen.blit(name_surface, name_rect)
                
                # Estadísticas
                if species_name in self.trainer.generation_stats:
                    stats = self.trainer.generation_stats[species_name]
                    fitness_text = f"Fitness: {stats['best_fitness']:.0f}"
                    wins_text = f"Wins: {self.species_wins[species_name]}"
                    
                    fitness_surface = self.font_small.render(fitness_text, True, self.config.WHITE)
                    wins_surface = self.font_small.render(wins_text, True, self.config.WHITE)
                    
                    fitness_rect = fitness_surface.get_rect(center=(x_pos, y_base + 20))
                    wins_rect = wins_surface.get_rect(center=(x_pos, y_base + 35))
                    
                    self.screen.blit(fitness_surface, fitness_rect)
                    self.screen.blit(wins_surface, wins_rect)
        
        # Información del sistema en la parte inferior
        bottom_y = self.config.WINDOW_HEIGHT - 25
        
        # Estado actual
        mode_text = "🧬 ENTRENANDO" if self.training_active else "🎮 DEMOSTRACIÓN"
        mode_surface = self.font_small.render(mode_text, True, self.config.WHITE)
        self.screen.blit(mode_surface, (10, bottom_y))
        
        # Generación actual
        gen_text = f"Gen: {self.current_generation}"
        gen_surface = self.font_small.render(gen_text, True, self.config.WHITE)
        self.screen.blit(gen_surface, (150, bottom_y))
        
        # Batallas totales
        battles_text = f"Batallas: {self.total_battles}"
        battles_surface = self.font_small.render(battles_text, True, self.config.WHITE)
        self.screen.blit(battles_surface, (250, bottom_y))
        
        # Uptime
        uptime = datetime.now() - self.session_start
        uptime_text = f"Uptime: {str(uptime).split('.')[0]}"
        uptime_surface = self.font_small.render(uptime_text, True, self.config.WHITE)
        uptime_rect = uptime_surface.get_rect()
        uptime_rect.right = self.config.WINDOW_WIDTH - 10
        uptime_rect.y = bottom_y
        self.screen.blit(uptime_surface, uptime_rect)
        
        # Instrucciones
        if not self.training_active and not self.demo_active:
            instructions = "Presiona ESPACIO para iniciar | Q para salir"
            inst_surface = self.font_small.render(instructions, True, (128, 128, 128))
            inst_rect = inst_surface.get_rect(center=(self.config.WINDOW_WIDTH//2, bottom_y - 20))
            self.screen.blit(inst_surface, inst_rect)
    
    def run_perpetual(self):
        """Bucle principal perpetuo"""
        print("🚀 Iniciando modo perpetuo multi-especie...")
        
        # Auto-iniciar demostración
        self.demo_active = True
        self.start_new_battle()
        
        while self.running and self.perpetual_mode:
            try:
                # Procesar eventos
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        if not self.perpetual_mode:
                            self.running = False
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_SPACE:
                            self.toggle_training()
                        elif event.key == pygame.K_q:
                            print("👋 Salida solicitada")
                            self.perpetual_mode = False
                            self.running = False
                        elif event.key == pygame.K_r:
                            self.start_new_battle()
                
                # Actualizar lógica
                if self.training_active:
                    self.run_training_step()
                elif self.demo_active:
                    self.update_demo_battle()
                
                # Renderizar
                self.render_frame()
                self.clock.tick(self.config.FPS)
                
                # Control del LED
                if self.gpio_initialized:
                    led_state = int(time.time() * 2) % 2 if self.training_active else int(self.demo_active)
                    GPIO.output(24, led_state)
            
            except Exception as e:
                print(f"❌ Error en bucle principal: {e}")
                time.sleep(1)
        
        self.cleanup()
    
    def cleanup(self):
        """Limpia recursos al salir"""
        print("🧹 Limpiando recursos...")
        
        if self.demo_game:
            self.demo_game.close()
        
        if self.gpio_initialized:
            GPIO.cleanup()
        
        pygame.quit()
        print("👋 Recursos limpiados")

def main():
    """Función principal"""
    print("🖼️ Snake AI - Cuadro Evolutivo Multi-Especie")
    print("=" * 50)
    print("🎨 Evolución competitiva en tiempo real")
    print("🧬 4 especies compitiendo evolutivamente")
    print("🔄 Diseñado para funcionar 24/7")
    print()
    
    try:
        frame = MultiSpeciesPerpetualFrame()
        
        print("🎮 Controles disponibles:")
        print("   - ESPACIO: Alternar entrenamiento/demostración")
        print("   - R: Reiniciar batalla")
        print("   - Q: Salir")
        print()
        
        frame.run_perpetual()
        
    except KeyboardInterrupt:
        print("\n🛑 Interrumpido por el usuario")
    except Exception as e:
        print(f"❌ Error fatal: {e}")
        import traceback
        traceback.print_exc()
    
    print("🎨 ¡Gracias por usar el Cuadro Evolutivo Multi-Especie!")

if __name__ == "__main__":
    main()