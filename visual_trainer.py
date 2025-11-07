import pygame
import numpy as np
import time
import threading
from typing import List, Optional
from snake_game import SnakeGame, SnakeGameConfig
from neural_network import SnakeAI, create_optimized_ai_for_raspberry_pi
from genetic_algorithm import Genome
from trainer import EvolutionTrainer, TrainingConfig

class VisualTrainer:
    """Entrenador con visualización en tiempo real"""
    
    def __init__(self, config: TrainingConfig = None):
        self.config = config or TrainingConfig()
        self.config.plot_stats = False  # Desactivar matplotlib para usar pygame
        
        # Configuración de visualización
        self.window_width = 1000
        self.window_height = 700
        self.game_area_width = 400
        self.game_area_height = 400
        self.stats_area_width = 580
        
        # Inicializar pygame
        pygame.init()
        self.screen = pygame.display.set_mode((self.window_width, self.window_height))
        pygame.display.set_caption("Snake AI - Entrenamiento en Tiempo Real")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 18)
        
        # Colores
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.GREEN = (0, 255, 0)
        self.RED = (255, 0, 0)
        self.BLUE = (0, 0, 255)
        self.GRAY = (128, 128, 128)
        self.LIGHT_GRAY = (200, 200, 200)
        self.DARK_GREEN = (0, 150, 0)
        self.ORANGE = (255, 165, 0)
        
        # Estado de visualización
        self.current_best_genome = None
        self.current_generation = 0
        self.best_fitness = 0.0
        self.average_fitness = 0.0
        self.species_count = 0
        self.fitness_history = []
        self.generation_times = []
        
        # Juego para demostración del mejor
        self.demo_game = None
        self.demo_ai = None
        self.demo_running = False
        
        self.running = True
        
    def create_trainer(self):
        """Crea el entrenador base"""
        # Configurar para visualización
        self.config.show_best_every = 1  # Mostrar mejor en cada generación
        self.config.save_interval = 5
        
        # Crear IA para obtener parámetros
        sample_ai = create_optimized_ai_for_raspberry_pi()
        gene_count = sample_ai.get_parameter_count()
        
        # Crear entrenador personalizado
        from genetic_algorithm import GeneticAlgorithm
        
        self.genetic_algorithm = GeneticAlgorithm(
            population_size=self.config.population_size,
            gene_count=gene_count,
            mutation_rate=self.config.mutation_rate,
            mutation_strength=self.config.mutation_strength,
            crossover_rate=self.config.crossover_rate,
            species_threshold=self.config.species_threshold,
            max_stagnation=self.config.max_stagnation
        )
        
        print(f"Entrenador visual creado: {self.config.population_size} individuos, {gene_count} genes")
    
    def evaluate_population_visual(self, population: List[Genome]) -> List[float]:
        """Evalúa población con actualización visual"""
        fitness_scores = [0.0] * len(population)
        
        # Evaluar cada genoma secuencialmente para poder mostrar progreso
        for i, genome in enumerate(population):
            if not self.running:
                break
            
            # Crear IA temporal
            ai = create_optimized_ai_for_raspberry_pi()
            ai.load_genome(genome)
            
            total_fitness = 0.0
            
            # Jugar múltiples partidas
            for game_num in range(self.config.games_per_genome):
                game = SnakeGame(headless=True)
                steps = 0
                
                while game.is_alive and steps < self.config.max_steps_per_game:
                    state = game.get_state()
                    action = ai.get_action(state)
                    reward, game_over = game.step(action)
                    steps += 1
                    
                    if game_over:
                        break
                
                total_fitness += game.get_fitness()
                game.close()
            
            fitness_scores[i] = total_fitness / self.config.games_per_genome
            
            # Actualizar visualización cada 10 genomas
            if i % 10 == 0:
                progress_text = f"Evaluando: {i+1}/{len(population)}"
                self.draw_evaluation_progress(progress_text, i / len(population))
                pygame.display.flip()
                
                # Procesar eventos
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False
                        return fitness_scores
        
        return fitness_scores
    
    def draw_evaluation_progress(self, text: str, progress: float):
        """Dibuja el progreso de evaluación"""
        # Limpiar área de stats
        stats_rect = pygame.Rect(self.game_area_width, 0, self.stats_area_width, self.window_height)
        pygame.draw.rect(self.screen, self.WHITE, stats_rect)
        
        # Título
        title = self.font.render("EVALUANDO POBLACIÓN", True, self.BLACK)
        self.screen.blit(title, (self.game_area_width + 20, 20))
        
        # Texto de progreso
        progress_surface = self.font.render(text, True, self.BLACK)
        self.screen.blit(progress_surface, (self.game_area_width + 20, 60))
        
        # Barra de progreso
        progress_rect = pygame.Rect(self.game_area_width + 20, 90, 400, 20)
        pygame.draw.rect(self.screen, self.LIGHT_GRAY, progress_rect)
        
        filled_width = int(400 * progress)
        filled_rect = pygame.Rect(self.game_area_width + 20, 90, filled_width, 20)
        pygame.draw.rect(self.screen, self.GREEN, filled_rect)
        
        # Porcentaje
        percent_text = f"{progress * 100:.1f}%"
        percent_surface = self.small_font.render(percent_text, True, self.BLACK)
        self.screen.blit(percent_surface, (self.game_area_width + 450, 92))
    
    def start_demo_game(self, genome: Genome):
        """Inicia juego de demostración con el mejor genoma"""
        if self.demo_game:
            self.demo_game.close()
        
        self.demo_game = SnakeGame(headless=False)  # Crear con ventana propia también
        self.demo_ai = create_optimized_ai_for_raspberry_pi()
        self.demo_ai.load_genome(genome)
        self.demo_running = True
    
    def update_demo_game(self):
        """Actualiza el juego de demostración"""
        if not self.demo_running or not self.demo_game or not self.demo_ai:
            return
        
        if self.demo_game.is_alive:
            state = self.demo_game.get_state()
            action = self.demo_ai.get_action(state)
            reward, game_over = self.demo_game.step(action)
            
            if game_over:
                print(f"Demo terminada: Puntuación {self.demo_game.score}, Pasos {self.demo_game.steps}")
                time.sleep(1)
                self.demo_game.reset()
        
        # Dibujar el juego en nuestra ventana
        self.draw_demo_game()
    
    def draw_demo_game(self):
        """Dibuja el juego de demostración en nuestra ventana"""
        if not self.demo_game:
            return
        
        # Área del juego
        game_rect = pygame.Rect(20, 20, self.game_area_width - 40, self.game_area_height - 40)
        pygame.draw.rect(self.screen, self.BLACK, game_rect)
        
        # Calcular tamaño de celda
        grid_width = self.demo_game.config.GRID_WIDTH
        grid_height = self.demo_game.config.GRID_HEIGHT
        cell_width = (self.game_area_width - 40) // grid_width
        cell_height = (self.game_area_height - 40) // grid_height
        
        # Dibujar serpiente
        for segment in self.demo_game.snake:
            x, y = segment
            rect = pygame.Rect(
                20 + x * cell_width,
                20 + y * cell_height,
                cell_width - 1,
                cell_height - 1
            )
            color = self.DARK_GREEN if segment == self.demo_game.snake[0] else self.GREEN
            pygame.draw.rect(self.screen, color, rect)
        
        # Dibujar comida
        food_x, food_y = self.demo_game.food
        food_rect = pygame.Rect(
            20 + food_x * cell_width,
            20 + food_y * cell_height,
            cell_width - 1,
            cell_height - 1
        )
        pygame.draw.rect(self.screen, self.RED, food_rect)
        
        # Título del juego
        demo_title = self.font.render(f"Generación {self.current_generation}", True, self.WHITE)
        self.screen.blit(demo_title, (25, 25))
        
        # Puntuación
        score_text = self.small_font.render(f"Puntuación: {self.demo_game.score}", True, self.WHITE)
        self.screen.blit(score_text, (25, self.game_area_height - 35))
        
        # Pasos
        steps_text = self.small_font.render(f"Pasos: {self.demo_game.steps}", True, self.WHITE)
        self.screen.blit(steps_text, (150, self.game_area_height - 35))
    
    def draw_stats(self):
        """Dibuja estadísticas de entrenamiento"""
        # Limpiar área de stats
        stats_rect = pygame.Rect(self.game_area_width, 0, self.stats_area_width, self.window_height)
        pygame.draw.rect(self.screen, self.WHITE, stats_rect)
        
        x_offset = self.game_area_width + 20
        y_offset = 20
        
        # Título
        title = self.font.render("ESTADÍSTICAS", True, self.BLACK)
        self.screen.blit(title, (x_offset, y_offset))
        y_offset += 40
        
        # Generación actual
        gen_text = self.font.render(f"Generación: {self.current_generation}", True, self.BLACK)
        self.screen.blit(gen_text, (x_offset, y_offset))
        y_offset += 30
        
        # Mejor fitness
        best_text = self.font.render(f"Mejor Fitness: {self.best_fitness:.2f}", True, self.DARK_GREEN)
        self.screen.blit(best_text, (x_offset, y_offset))
        y_offset += 25
        
        # Fitness promedio
        avg_text = self.font.render(f"Fitness Promedio: {self.average_fitness:.2f}", True, self.BLUE)
        self.screen.blit(avg_text, (x_offset, y_offset))
        y_offset += 25
        
        # Número de especies
        species_text = self.font.render(f"Especies: {self.species_count}", True, self.ORANGE)
        self.screen.blit(species_text, (x_offset, y_offset))
        y_offset += 40
        
        # Gráfico simple de fitness
        if len(self.fitness_history) > 1:
            self.draw_fitness_graph(x_offset, y_offset)
        

    
    def draw_fitness_graph(self, x: int, y: int):
        """Dibuja un gráfico simple de fitness"""
        graph_width = 400
        graph_height = 150
        
        # Fondo del gráfico
        graph_rect = pygame.Rect(x, y, graph_width, graph_height)
        pygame.draw.rect(self.screen, self.LIGHT_GRAY, graph_rect)
        pygame.draw.rect(self.screen, self.BLACK, graph_rect, 2)
        
        # Título
        graph_title = self.small_font.render("Evolución del Fitness", True, self.BLACK)
        self.screen.blit(graph_title, (x + 5, y - 20))
        
        if len(self.fitness_history) < 2:
            return
        
        # Calcular escala
        max_fitness = max(self.fitness_history) if self.fitness_history else 1
        min_fitness = min(self.fitness_history) if self.fitness_history else 0
        fitness_range = max_fitness - min_fitness if max_fitness > min_fitness else 1
        
        # Dibujar líneas
        points = []
        for i, fitness in enumerate(self.fitness_history):
            px = x + (i * graph_width) // len(self.fitness_history)
            py = y + graph_height - int(((fitness - min_fitness) / fitness_range) * graph_height)
            points.append((px, py))
        
        if len(points) > 1:
            pygame.draw.lines(self.screen, self.BLUE, False, points, 2)
        
        # Etiquetas
        max_label = self.small_font.render(f"{max_fitness:.1f}", True, self.BLACK)
        self.screen.blit(max_label, (x + graph_width + 5, y))
        
        min_label = self.small_font.render(f"{min_fitness:.1f}", True, self.BLACK)
        self.screen.blit(min_label, (x + graph_width + 5, y + graph_height - 15))
    
    def run_visual_training(self):
        """Ejecuta el entrenamiento con visualización"""
        print("=== ENTRENAMIENTO VISUAL INICIADO ===")
        self.create_trainer()
        
        paused = False
        
        try:
            for generation in range(self.config.max_generations):
                if not self.running:
                    break
                
                self.current_generation = generation + 1
                start_time = time.time()
                
                # Procesar eventos
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False
                        break
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            self.running = False
                            break
                        elif event.key == pygame.K_SPACE:
                            paused = not paused
                            print("Pausado" if paused else "Reanudado")
                        elif event.key == pygame.K_r:
                            if self.demo_game:
                                self.demo_game.reset()
                
                if not self.running:
                    break
                
                if paused:
                    # Solo mostrar interfaz cuando está pausado
                    self.screen.fill(self.WHITE)
                    pause_text = self.font.render("PAUSADO", True, self.BLACK)
                    text_rect = pause_text.get_rect(center=(self.window_width//2, self.window_height//2))
                    self.screen.blit(pause_text, text_rect)
                    pygame.display.flip()
                    self.clock.tick(30)
                    continue
                
                print(f"\n--- Generación {generation + 1}/{self.config.max_generations} ---")
                
                # Evaluar población
                fitness_scores = self.evaluate_population_visual(self.genetic_algorithm.population)
                
                if not self.running:
                    break
                
                # Evolucionar
                self.genetic_algorithm.evolve(fitness_scores)
                
                # Actualizar estadísticas
                stats = self.genetic_algorithm.get_stats()
                self.best_fitness = stats['best_fitness']
                self.average_fitness = stats['average_fitness']
                self.species_count = stats['species_count']
                self.fitness_history.append(self.average_fitness)
                
                generation_time = time.time() - start_time
                self.generation_times.append(generation_time)
                
                print(f"Mejor fitness: {self.best_fitness:.2f}")
                print(f"Fitness promedio: {self.average_fitness:.2f}")
                print(f"Especies: {self.species_count}")
                print(f"Tiempo: {generation_time:.2f}s")
                
                # Iniciar demo con el mejor genoma
                if self.genetic_algorithm.best_genome:
                    self.start_demo_game(self.genetic_algorithm.best_genome)
                
                # Actualizar visualización
                for _ in range(60):  # Mostrar demo por ~2 segundos
                    if not self.running:
                        break
                    
                    # Procesar eventos
                    for event in pygame.event.get():
                        if event.type == pygame.QUIT:
                            self.running = False
                            break
                        elif event.type == pygame.KEYDOWN:
                            if event.key == pygame.K_ESCAPE:
                                self.running = False
                                break
                            elif event.key == pygame.K_SPACE:
                                paused = True
                                break
                    
                    if paused:
                        break
                    
                    # Limpiar pantalla
                    self.screen.fill(self.WHITE)
                    
                    # Actualizar y dibujar demo
                    self.update_demo_game()
                    
                    # Dibujar estadísticas
                    self.draw_stats()
                    
                    # Actualizar pantalla
                    pygame.display.flip()
                    self.clock.tick(30)
                
                # Criterio de parada
                if self.best_fitness > 1000:
                    print(f"¡Objetivo alcanzado! Fitness: {self.best_fitness}")
                    break
        
        except KeyboardInterrupt:
            print("\nEntrenamiento interrumpido")
        
        finally:
            if self.demo_game:
                self.demo_game.close()
            pygame.quit()
            
            print(f"Entrenamiento completado. Generaciones: {self.current_generation}")
            print(f"Mejor fitness: {self.best_fitness:.2f}")

def run_visual_training():
    """Función para ejecutar entrenamiento visual"""
    config = TrainingConfig()
    config.population_size = 50  # Reducir para mejor visualización
    config.max_generations = 500
    config.games_per_genome = 2
    config.use_multiprocessing = False  # Desactivar para visualización
    
    trainer = VisualTrainer(config)
    trainer.run_visual_training()

if __name__ == "__main__":
    run_visual_training()