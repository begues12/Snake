"""
Snake AI - Cuadro Evolutivo para Raspberry Pi
============================================

Una aplicación que funciona como un cuadro digital interactivo donde puedes ver
cómo evoluciona la IA de Snake en tiempo real. Perfecto para Raspberry Pi con
un botón físico para iniciar/pausar el entrenamiento.

Características:
- Nunca se cierra automáticamente
- Estadísticas en tiempo real en el lateral
- Botón para iniciar/pausar entrenamiento
- Optimizado para funcionar 24/7
- Visualización continua de la mejor IA
"""

import pygame
import numpy as np
import time
import threading
import json
import os
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import math

from snake_game import SnakeGame, SnakeGameConfig
from neural_network import SnakeAI, create_optimized_ai_for_raspberry_pi
from genetic_algorithm import GeneticAlgorithm, Genome
from trainer import TrainingConfig

# Intentar importar el sistema mejorado
try:
    from improved_trainer import ImprovedEvolutionTrainer
    from improved_training_system import ImprovedRewardSystem, ImprovedStateRepresentation
    IMPROVED_SYSTEM_AVAILABLE = True
    print("🚀 Sistema de entrenamiento mejorado cargado")
except ImportError:
    IMPROVED_SYSTEM_AVAILABLE = False
    print("⚠️  Sistema mejorado no disponible, usando sistema básico")
from frame_config import FrameConfig

class EvolutionaryFrame:
    """Cuadro evolutivo que muestra el progreso de la IA constantemente"""
    
    def __init__(self):
        # Cargar configuración
        self.config = FrameConfig()
        
        # Adaptar para Raspberry Pi si es necesario
        try:
            import subprocess
            result = subprocess.run(['cat', '/proc/device-tree/model'], 
                                  capture_output=True, text=True)
            if 'Raspberry Pi' in result.stdout:
                self.config.adapt_for_raspberry_pi()
        except:
            pass
        
        # Aplicar configuración
        self.WINDOW_WIDTH = self.config.display.window_width
        self.WINDOW_HEIGHT = self.config.display.window_height  
        self.GAME_SIZE = self.config.display.game_size
        self.STATS_WIDTH = self.WINDOW_WIDTH - self.GAME_SIZE - 40
        
        # Inicializar Pygame
        pygame.init()
        
        # Configurar pantalla según configuración
        display_size, display_flags = self.config.get_pygame_display_mode()
        self.screen = pygame.display.set_mode(display_size, display_flags)
        
        if self.config.display.fullscreen:
            self.WINDOW_WIDTH, self.WINDOW_HEIGHT = self.screen.get_size()
            self.GAME_SIZE = min(self.WINDOW_WIDTH, self.WINDOW_HEIGHT) - 200
            self.STATS_WIDTH = self.WINDOW_WIDTH - self.GAME_SIZE - 40
        
        pygame.display.set_caption("Snake AI - Cuadro Evolutivo")
        
        # Configurar fuentes con escala de configuración
        scale = self.config.ui.font_scale
        self.font_large = pygame.font.Font(None, int(self.config.ui.large_size * scale))
        self.font_medium = pygame.font.Font(None, int(self.config.ui.medium_size * scale))
        self.font_small = pygame.font.Font(None, int(self.config.ui.small_size * scale))
        self.font_title = pygame.font.Font(None, int(self.config.ui.title_size * scale))
        
        # Cargar colores desde configuración
        self.colors = self.config.get_color_palette()
        
        # Estado del sistema
        self.running = True
        self.training_active = False
        self.training_paused = False
        self.button_pressed = False
        
        # Configuración de entrenamiento desde config
        self.training_config = TrainingConfig()
        self.training_config.population_size = self.config.training.population_size
        self.training_config.max_generations = self.config.training.max_generations
        self.training_config.games_per_genome = self.config.training.games_per_genome
        self.training_config.use_multiprocessing = self.config.training.use_multiprocessing
        self.training_config.save_interval = self.config.training.save_interval
        
        # Sistema de IA
        self.genetic_algorithm = None
        self.current_ai = None
        self.demo_game = None
        
        # Estadísticas
        self.stats = {
            'generation': 0,
            'best_fitness': 0.0,
            'avg_fitness': 0.0,
            'species_count': 0,
            'total_games_played': 0,
            'training_time': timedelta(),
            'best_score_ever': 0,
            'generations_without_improvement': 0,
            'population_size': self.training_config.population_size
        }
        
        # Historial para gráficos
        self.fitness_history = []
        self.score_history = []
        self.species_history = []
        self.max_history_length = 100
        
        # Estado del juego demo
        self.demo_stats = {
            'current_score': 0,
            'current_steps': 0,
            'games_this_session': 0,
            'best_score_this_session': 0
        }
        
        # Timing
        self.clock = pygame.time.Clock()
        self.last_save_time = time.time()
        self.training_start_time = None
        self.frame_count = 0
        
        # Cargar datos anteriores si existen
        self.load_previous_session()
        
        print("🖼️  Cuadro Evolutivo iniciado")
        print("   - Presiona ESPACIO para iniciar/pausar entrenamiento")
        print("   - Presiona Q para salir")
        print("   - Presiona R para reiniciar entrenamiento")
        print("   - Presiona S para guardar estado actual")
    
    def load_previous_session(self):
        """Carga la sesión anterior si existe"""
        try:
            if os.path.exists("saved_models/frame_session.json"):
                with open("saved_models/frame_session.json", 'r') as f:
                    data = json.load(f)
                
                self.stats.update(data.get('stats', {}))
                self.fitness_history = data.get('fitness_history', [])[-self.max_history_length:]
                self.score_history = data.get('score_history', [])[-self.max_history_length:]
                self.species_history = data.get('species_history', [])[-self.max_history_length:]
                
                print(f"📁 Sesión anterior cargada: Gen {self.stats['generation']}, Mejor fitness: {self.stats['best_fitness']:.1f}")
        except Exception as e:
            print(f"⚠️  No se pudo cargar sesión anterior: {e}")
    
    def save_session(self):
        """Guarda el estado actual de la sesión"""
        try:
            os.makedirs("saved_models", exist_ok=True)
            
            session_data = {
                'stats': self.stats,
                'fitness_history': self.fitness_history,
                'score_history': self.score_history,
                'species_history': self.species_history,
                'timestamp': datetime.now().isoformat()
            }
            
            with open("saved_models/frame_session.json", 'w') as f:
                json.dump(session_data, f, indent=2, default=str)
            
            print("💾 Sesión guardada")
        except Exception as e:
            print(f"❌ Error guardando sesión: {e}")
    
    def setup_training(self):
        """Configura el sistema de entrenamiento"""
        if self.genetic_algorithm is None:
            # Crear IA para obtener parámetros
            sample_ai = create_optimized_ai_for_raspberry_pi()
            gene_count = sample_ai.get_parameter_count()
            
            # Inicializar algoritmo genético
            self.genetic_algorithm = GeneticAlgorithm(
                population_size=self.training_config.population_size,
                gene_count=gene_count,
                mutation_rate=0.2,
                mutation_strength=0.3,
                crossover_rate=0.75,
                species_threshold=2.5,
                max_stagnation=25
            )
            
            print(f"🧬 Sistema genético inicializado: {gene_count} genes, {self.training_config.population_size} población")
        
        # Crear juego demo
        if self.demo_game is None:
            self.demo_game = SnakeGame(headless=True)
            self.current_ai = create_optimized_ai_for_raspberry_pi()
    
    def evaluate_population(self) -> List[float]:
        """Evalúa la población actual usando el sistema mejorado si está disponible"""
        fitness_scores = []
        
        # Usar sistema mejorado si está disponible
        if IMPROVED_SYSTEM_AVAILABLE:
            return self.evaluate_population_improved()
        
        # Sistema básico como fallback
        for i, genome in enumerate(self.genetic_algorithm.population):
            if not self.training_active:
                break
            
            # Crear IA temporal
            ai = create_optimized_ai_for_raspberry_pi()
            ai.load_genome(genome)
            
            total_fitness = 0.0
            for _ in range(self.training_config.games_per_genome):
                game = SnakeGame(headless=True)
                steps = 0
                
                while game.is_alive and steps < 400:
                    state = game.get_state()
                    action = ai.get_action(state)
                    reward, game_over = game.step(action)
                    steps += 1
                    
                    if game_over:
                        break
                
                total_fitness += game.get_fitness()
                self.stats['total_games_played'] += 1
                game.close()
            
            fitness_scores.append(total_fitness / self.training_config.games_per_genome)
        
        return fitness_scores
    
    def evaluate_population_improved(self) -> List[float]:
        """Evalúa la población usando el sistema mejorado"""
        fitness_scores = []
        
        # Inicializar sistema de recompensas mejorado
        reward_system = ImprovedRewardSystem()
        
        for i, genome in enumerate(self.genetic_algorithm.population):
            if not self.training_active:
                break
            
            # Crear IA temporal
            ai = create_optimized_ai_for_raspberry_pi()
            ai.load_genome(genome)
            
            total_fitness = 0.0
            
            for _ in range(self.training_config.games_per_genome):
                game = SnakeGame(headless=True)
                reward_system.reset()
                steps = 0
                accumulated_reward = 0.0
                last_score = 0
                
                while game.is_alive and steps < 500:
                    state = game.get_state()
                    action = ai.get_action(state)
                    reward, game_over = game.step(action)
                    steps += 1
                    
                    # Calcular recompensa mejorada
                    food_eaten = game.score > last_score
                    if food_eaten:
                        last_score = game.score
                    
                    # Preparar estado del juego para el sistema de recompensas
                    game_state = {
                        'is_alive': game.is_alive,
                        'food_eaten': food_eaten,
                        'score': game.score,
                        'steps': steps,
                        'snake_length': len(game.snake),
                        'head_position': game.snake[0],
                        'food_position': game.food
                    }
                    
                    improved_reward = reward_system.calculate_reward(game_state, action)
                    accumulated_reward += improved_reward
                    
                    if game_over:
                        break
                
                # Usar fitness basado en las recompensas acumuladas
                base_fitness = game.get_fitness()
                total_fitness += accumulated_reward + base_fitness
                self.stats['total_games_played'] += 1
                game.close()
            
            fitness_scores.append(total_fitness / self.training_config.games_per_genome)
        
        return fitness_scores
    
    def train_one_generation(self):
        """Entrena una generación"""
        if not self.genetic_algorithm:
            return
        
        # Evaluar población
        fitness_scores = self.evaluate_population()
        
        if not self.training_active or not fitness_scores:
            return
        
        # Evolucionar
        self.genetic_algorithm.evolve(fitness_scores)
        
        # Actualizar estadísticas
        ga_stats = self.genetic_algorithm.get_stats()
        
        old_best = self.stats['best_fitness']
        self.stats['generation'] = ga_stats['generation']
        self.stats['best_fitness'] = ga_stats['best_fitness']
        self.stats['avg_fitness'] = ga_stats['average_fitness']
        self.stats['species_count'] = ga_stats['species_count']
        
        # Tracking de mejoras
        if ga_stats['best_fitness'] > old_best:
            self.stats['generations_without_improvement'] = 0
            print(f"🎉 ¡Nueva mejor fitness! {ga_stats['best_fitness']:.1f}")
        else:
            self.stats['generations_without_improvement'] += 1
        
        # Actualizar historial
        self.fitness_history.append(ga_stats['average_fitness'])
        self.species_history.append(ga_stats['species_count'])
        
        # Mantener tamaño del historial
        if len(self.fitness_history) > self.max_history_length:
            self.fitness_history.pop(0)
            self.species_history.pop(0)
        
        # Actualizar IA demo con el mejor genoma
        if self.genetic_algorithm.best_genome:
            self.current_ai.load_genome(self.genetic_algorithm.best_genome)
        
        print(f"Gen {self.stats['generation']}: Best={ga_stats['best_fitness']:.1f}, Avg={ga_stats['average_fitness']:.1f}, Species={ga_stats['species_count']}")
    
    def update_demo_game(self):
        """Actualiza el juego de demostración"""
        if not self.demo_game or not self.current_ai:
            return
        
        if self.demo_game.is_alive:
            # IA juega
            state = self.demo_game.get_state()
            action = self.current_ai.get_action(state)
            reward, game_over = self.demo_game.step(action)
            
            # Actualizar stats del demo
            self.demo_stats['current_score'] = self.demo_game.score
            self.demo_stats['current_steps'] = self.demo_game.steps
            
            if game_over:
                # Juego terminado
                score = self.demo_game.score
                self.demo_stats['games_this_session'] += 1
                
                if score > self.demo_stats['best_score_this_session']:
                    self.demo_stats['best_score_this_session'] = score
                
                if score > self.stats['best_score_ever']:
                    self.stats['best_score_ever'] = score
                
                self.score_history.append(score)
                if len(self.score_history) > self.max_history_length:
                    self.score_history.pop(0)
                
                # Reiniciar juego
                self.demo_game.reset()
                self.demo_stats['current_score'] = 0
                self.demo_stats['current_steps'] = 0
    
    def draw_game(self):
        """Dibuja el juego principal"""
        game_x = 20
        game_y = 60
        
        # Fondo del juego
        game_rect = pygame.Rect(game_x, game_y, self.GAME_SIZE, self.GAME_SIZE)
        pygame.draw.rect(self.screen, self.colors['game_bg'], game_rect)
        pygame.draw.rect(self.screen, self.colors['grid_line'], game_rect, 2)
        
        if not self.demo_game:
            # Mensaje de espera
            waiting_text = self.font_medium.render("Presiona ESPACIO para iniciar", True, self.colors['text_secondary'])
            text_rect = waiting_text.get_rect(center=(game_x + self.GAME_SIZE//2, game_y + self.GAME_SIZE//2))
            self.screen.blit(waiting_text, text_rect)
            return
        
        # Calcular tamaño de celda
        grid_size = self.demo_game.config.GRID_SIZE
        grid_width = self.demo_game.config.GRID_WIDTH
        grid_height = self.demo_game.config.GRID_HEIGHT
        cell_size = self.GAME_SIZE // max(grid_width, grid_height)
        
        # Dibujar grilla sutil
        for x in range(0, self.GAME_SIZE, cell_size):
            pygame.draw.line(self.screen, self.colors['grid_line'], 
                           (game_x + x, game_y), (game_x + x, game_y + self.GAME_SIZE))
        for y in range(0, self.GAME_SIZE, cell_size):
            pygame.draw.line(self.screen, self.colors['grid_line'], 
                           (game_x, game_y + y), (game_x + self.GAME_SIZE, game_y + y))
        
        # Dibujar serpiente
        for i, segment in enumerate(self.demo_game.snake):
            x, y = segment
            rect = pygame.Rect(
                game_x + x * cell_size + 1,
                game_y + y * cell_size + 1,
                cell_size - 2,
                cell_size - 2
            )
            
            # Cabeza más brillante
            color = self.colors['snake_head'] if i == 0 else self.colors['snake']
            pygame.draw.rect(self.screen, color, rect)
            
            # Efecto de brillo en la cabeza
            if i == 0:
                inner_rect = pygame.Rect(rect.x + 2, rect.y + 2, rect.width - 4, rect.height - 4)
                pygame.draw.rect(self.screen, (100, 255, 200), inner_rect)
        
        # Dibujar comida con efecto pulsante
        food_x, food_y = self.demo_game.food
        pulse = abs(math.sin(time.time() * 3)) * 0.3 + 0.7
        food_color = (int(255 * pulse), int(100 * pulse), int(100 * pulse))
        
        food_rect = pygame.Rect(
            game_x + food_x * cell_size + 1,
            game_y + food_y * cell_size + 1,
            cell_size - 2,
            cell_size - 2
        )
        pygame.draw.rect(self.screen, food_color, food_rect)
        
        # Título del juego
        title_text = f"🐍 Generación {self.stats['generation']}"
        if self.training_active and not self.training_paused:
            title_text += " (Entrenando...)"
        elif self.training_paused:
            title_text += " (Pausado)"
        
        title_surface = self.font_large.render(title_text[:30], True, self.colors['text_primary'])
        self.screen.blit(title_surface, (game_x, 20))
        
        # Estado del juego actual
        game_info = f"Puntuación: {self.demo_stats['current_score']} | Pasos: {self.demo_stats['current_steps']}"
        info_surface = self.font_small.render(game_info, True, self.colors['text_secondary'])
        self.screen.blit(info_surface, (game_x, game_y + self.GAME_SIZE + 10))
    
    def draw_stats_panel(self):
        """Dibuja el panel de estadísticas lateral"""
        stats_x = self.GAME_SIZE + 60
        stats_y = 20
        panel_width = self.STATS_WIDTH - 40
        
        # Fondo del panel
        panel_rect = pygame.Rect(stats_x - 10, stats_y - 10, panel_width + 20, self.WINDOW_HEIGHT - 40)
        pygame.draw.rect(self.screen, self.colors['stats_bg'], panel_rect)
        pygame.draw.rect(self.screen, self.colors['grid_line'], panel_rect, 2)
        
        y_offset = stats_y
        
        # Título
        title = self.font_title.render("EVOLUCIÓN", True, self.colors['accent'])
        self.screen.blit(title, (stats_x, y_offset))
        y_offset += 60
        
        # Estadísticas principales
        main_stats = [
            ("Generación", f"{self.stats['generation']:,}"),
            ("Mejor Fitness", f"{self.stats['best_fitness']:.1f}"),
            ("Fitness Promedio", f"{self.stats['avg_fitness']:.1f}"),
            ("Especies", f"{self.stats['species_count']}"),
            ("Mejor Puntuación", f"{self.stats['best_score_ever']}"),
            ("Sin Mejoras", f"{self.stats['generations_without_improvement']} gen"),
        ]
        
        for label, value in main_stats:
            # Etiqueta
            label_surface = self.font_small.render(label + ":", True, self.colors['text_secondary'])
            self.screen.blit(label_surface, (stats_x, y_offset))
            
            # Valor
            color = self.colors['accent'] if 'Mejor' in label else self.colors['text_primary']
            if 'Sin Mejoras' in label and self.stats['generations_without_improvement'] > 20:
                color = self.colors['warning']
            
            value_surface = self.font_medium.render(str(value), True, color)
            self.screen.blit(value_surface, (stats_x + 120, y_offset - 2))
            
            y_offset += 30
        
        y_offset += 20
        
        # Estadísticas de sesión
        session_title = self.font_medium.render("SESIÓN ACTUAL", True, self.colors['text_primary'])
        self.screen.blit(session_title, (stats_x, y_offset))
        y_offset += 35
        
        session_stats = [
            ("Juegos Jugados", f"{self.demo_stats['games_this_session']:,}"),
            ("Total Simulados", f"{self.stats['total_games_played']:,}"),
            ("Mejor Esta Sesión", f"{self.demo_stats['best_score_this_session']}"),
        ]
        
        for label, value in session_stats:
            label_surface = self.font_small.render(label + ":", True, self.colors['text_secondary'])
            self.screen.blit(label_surface, (stats_x, y_offset))
            
            value_surface = self.font_small.render(str(value), True, self.colors['text_primary'])
            self.screen.blit(value_surface, (stats_x + 120, y_offset))
            
            y_offset += 25
        
        y_offset += 30
        
        # Gráfico de fitness
        if len(self.fitness_history) > 1:
            self.draw_fitness_graph(stats_x, y_offset, panel_width - 20, 120)
            y_offset += 150
        
        # Gráfico de especies
        if len(self.species_history) > 1:
            self.draw_species_graph(stats_x, y_offset, panel_width - 20, 80)
            y_offset += 110
        
        # Progreso general
        if self.stats['best_fitness'] > 0:
            progress_title = self.font_small.render("PROGRESO GENERAL", True, self.colors['text_secondary'])
            self.screen.blit(progress_title, (stats_x, y_offset))
            y_offset += 25
            
            # Barra de progreso (objetivo: 1000 fitness)
            target_fitness = 1000
            progress = min(self.stats['best_fitness'] / target_fitness, 1.0)
            
            bar_rect = pygame.Rect(stats_x, y_offset, panel_width - 20, 20)
            pygame.draw.rect(self.screen, self.colors['progress_bg'], bar_rect)
            
            fill_width = int((panel_width - 20) * progress)
            if fill_width > 0:
                fill_rect = pygame.Rect(stats_x, y_offset, fill_width, 20)
                pygame.draw.rect(self.screen, self.colors['progress_fill'], fill_rect)
            
            pygame.draw.rect(self.screen, self.colors['grid_line'], bar_rect, 1)
            
            progress_text = f"{progress * 100:.1f}%"
            progress_surface = self.font_small.render(progress_text, True, self.colors['text_primary'])
            text_rect = progress_surface.get_rect(center=(bar_rect.centerx, bar_rect.centery))
            self.screen.blit(progress_surface, text_rect)
        
        # Controles en la parte inferior
        controls_y = self.WINDOW_HEIGHT - 120
        controls_title = self.font_small.render("CONTROLES:", True, self.colors['text_secondary'])
        self.screen.blit(controls_title, (stats_x, controls_y))
        
        controls = [
            "ESPACIO - Iniciar/Pausar",
            "R - Reiniciar",
            "S - Guardar",
            "Q - Salir"
        ]
        
        for i, control in enumerate(controls):
            control_surface = self.font_small.render(control, True, self.colors['text_secondary'])
            self.screen.blit(control_surface, (stats_x, controls_y + 20 + i * 20))
    
    def draw_fitness_graph(self, x: int, y: int, width: int, height: int):
        """Dibuja gráfico de evolución del fitness"""
        if len(self.fitness_history) < 2:
            return
        
        # Título
        title = self.font_small.render("FITNESS PROMEDIO", True, self.colors['text_secondary'])
        self.screen.blit(title, (x, y))
        y += 20
        
        # Fondo del gráfico
        graph_rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(self.screen, self.colors['progress_bg'], graph_rect)
        pygame.draw.rect(self.screen, self.colors['grid_line'], graph_rect, 1)
        
        # Calcular escala
        min_fitness = min(self.fitness_history)
        max_fitness = max(self.fitness_history)
        fitness_range = max_fitness - min_fitness if max_fitness > min_fitness else 1
        
        # Dibujar línea
        points = []
        for i, fitness in enumerate(self.fitness_history):
            px = x + (i * width) // len(self.fitness_history)
            py = y + height - int(((fitness - min_fitness) / fitness_range) * height)
            points.append((px, py))
        
        if len(points) > 1:
            pygame.draw.lines(self.screen, self.colors['accent'], False, points, 2)
        
        # Etiquetas
        max_label = self.font_small.render(f"{max_fitness:.0f}", True, self.colors['text_secondary'])
        self.screen.blit(max_label, (x + width + 5, y))
        
        min_label = self.font_small.render(f"{min_fitness:.0f}", True, self.colors['text_secondary'])
        self.screen.blit(min_label, (x + width + 5, y + height - 15))
    
    def draw_species_graph(self, x: int, y: int, width: int, height: int):
        """Dibuja gráfico de diversidad de especies"""
        if len(self.species_history) < 2:
            return
        
        # Título
        title = self.font_small.render("DIVERSIDAD DE ESPECIES", True, self.colors['text_secondary'])
        self.screen.blit(title, (x, y))
        y += 20
        
        # Fondo del gráfico
        graph_rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(self.screen, self.colors['progress_bg'], graph_rect)
        pygame.draw.rect(self.screen, self.colors['grid_line'], graph_rect, 1)
        
        # Calcular escala
        max_species = max(self.species_history) if self.species_history else 1
        
        # Dibujar barras
        bar_width = width // len(self.species_history)
        for i, species_count in enumerate(self.species_history):
            bar_height = int((species_count / max_species) * height)
            bar_x = x + i * bar_width
            bar_y = y + height - bar_height
            
            bar_rect = pygame.Rect(bar_x, bar_y, bar_width - 1, bar_height)
            pygame.draw.rect(self.screen, self.colors['warning'], bar_rect)
        
        # Etiqueta máxima
        max_label = self.font_small.render(f"{max_species}", True, self.colors['text_secondary'])
        self.screen.blit(max_label, (x + width + 5, y))
    
    def handle_button_press(self):
        """Maneja la presión del botón (físico o virtual)"""
        if not self.button_pressed:
            self.button_pressed = True
            
            if not self.training_active:
                # Iniciar entrenamiento
                self.start_training()
            else:
                # Pausar/reanudar
                self.training_paused = not self.training_paused
                print("⏸️  Pausado" if self.training_paused else "▶️  Reanudado")
    
    def start_training(self):
        """Inicia el entrenamiento"""
        if not self.training_active:
            self.setup_training()
            self.training_active = True
            self.training_paused = False
            self.training_start_time = time.time()
            print("🚀 Entrenamiento iniciado")
    
    def stop_training(self):
        """Detiene el entrenamiento"""
        self.training_active = False
        self.training_paused = False
        print("⏹️  Entrenamiento detenido")
    
    def reset_training(self):
        """Reinicia el entrenamiento desde cero"""
        self.stop_training()
        self.genetic_algorithm = None
        self.current_ai = None
        if self.demo_game:
            self.demo_game.close()
            self.demo_game = None
        
        # Resetear estadísticas
        self.stats.update({
            'generation': 0,
            'best_fitness': 0.0,
            'avg_fitness': 0.0,
            'species_count': 0,
            'total_games_played': 0,
            'best_score_ever': 0,
            'generations_without_improvement': 0
        })
        
        self.fitness_history.clear()
        self.score_history.clear()
        self.species_history.clear()
        
        self.demo_stats.update({
            'games_this_session': 0,
            'best_score_this_session': 0
        })
        
        print("🔄 Entrenamiento reiniciado")
    
    def run(self):
        """Bucle principal del cuadro evolutivo"""
        print("🖼️  Cuadro Evolutivo funcionando...")
        
        training_thread = None
        last_training_time = 0
        
        while self.running:
            current_time = time.time()
            
            # Procesar eventos
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        self.handle_button_press()
                    elif event.key == pygame.K_q:
                        self.running = False
                    elif event.key == pygame.K_r:
                        self.reset_training()
                    elif event.key == pygame.K_s:
                        self.save_session()
                elif event.type == pygame.KEYUP:
                    if event.key == pygame.K_SPACE:
                        self.button_pressed = False
            
            # Entrenamiento en hilo separado para no bloquear la visualización
            if (self.training_active and not self.training_paused and 
                current_time - last_training_time > 0.1):  # Limitar frecuencia
                
                if training_thread is None or not training_thread.is_alive():
                    training_thread = threading.Thread(target=self.train_one_generation)
                    training_thread.daemon = True
                    training_thread.start()
                    last_training_time = current_time
            
            # Actualizar juego demo
            if self.demo_game and self.current_ai:
                self.update_demo_game()
            
            # Actualizar tiempo de entrenamiento
            if self.training_active and self.training_start_time:
                self.stats['training_time'] = timedelta(seconds=current_time - self.training_start_time)
            
            # Renderizado
            self.screen.fill(self.colors['background'])
            self.draw_game()
            self.draw_stats_panel()
            
            # FPS counter
            self.frame_count += 1
            if self.frame_count % 60 == 0:
                fps = self.clock.get_fps()
                fps_text = self.font_small.render(f"FPS: {fps:.0f}", True, self.colors['text_secondary'])
                self.screen.blit(fps_text, (10, self.WINDOW_HEIGHT - 20))
            
            pygame.display.flip()
            self.clock.tick(self.config.display.target_fps)
            
            # Guardado automático cada 5 minutos
            if current_time - self.last_save_time > 300:
                self.save_session()
                self.last_save_time = current_time
        
        # Limpieza al salir
        self.save_session()
        if self.demo_game:
            self.demo_game.close()
        pygame.quit()
        print("👋 Cuadro Evolutivo cerrado")

def main():
    """Función principal"""
    try:
        frame = EvolutionaryFrame()
        frame.run()
    except KeyboardInterrupt:
        print("\n🛑 Interrumpido por el usuario")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()