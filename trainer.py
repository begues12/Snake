import pygame
import numpy as np
import matplotlib.pyplot as plt
import time
import os
import json
from typing import List, Dict, Optional, Tuple
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing as mp

from snake_game import SnakeGame, SnakeGameConfig
from genetic_algorithm import GeneticAlgorithm, Genome
from neural_network import SnakeAI, create_optimized_ai_for_raspberry_pi

class TrainingConfig:
    """Configuración para el entrenamiento"""
    def __init__(self):
        # Parámetros del algoritmo genético
        self.population_size = 100  # Reducido para Raspberry Pi
        self.mutation_rate = 0.15
        self.mutation_strength = 0.3
        self.crossover_rate = 0.75
        self.species_threshold = 3.0
        self.max_stagnation = 20
        
        # Parámetros de entrenamiento
        self.max_generations = 1000
        self.games_per_genome = 3  # Cada genoma juega múltiples partidas
        self.max_steps_per_game = 500  # Límite de pasos por juego
        
        # Configuración de guardado
        self.save_interval = 10  # Guardar cada N generaciones
        self.save_directory = "saved_models"
        
        # Configuración de visualización
        self.show_best_every = 5  # Mostrar el mejor cada N generaciones
        self.plot_stats = True
        
        # Configuración para Raspberry Pi
        self.use_multiprocessing = True
        self.max_workers = max(1, mp.cpu_count() - 1)  # Dejar un core libre

def evaluate_genome(args: Tuple[Genome, int, int, int]) -> Tuple[int, float]:
    """
    Evalúa un genoma ejecutando múltiples partidas
    Función independiente para permitir multiprocessing
    """
    genome, genome_id, games_per_genome, max_steps = args
    
    total_fitness = 0.0
    
    # Crear IA y cargar genoma
    ai = create_optimized_ai_for_raspberry_pi()
    ai.load_genome(genome)
    
    # Jugar múltiples partidas
    for game_num in range(games_per_genome):
        game = SnakeGame(headless=True)  # Sin interfaz gráfica para rapidez
        
        steps = 0
        while game.is_alive and steps < max_steps:
            # Obtener estado del juego
            state = game.get_state()
            
            # Obtener acción de la IA
            action = ai.get_action(state)
            
            # Ejecutar acción
            reward, game_over = game.step(action)
            
            steps += 1
            
            if game_over:
                break
        
        # Acumular fitness
        game_fitness = game.get_fitness()
        total_fitness += game_fitness
        
        game.close()
    
    # Fitness promedio de todas las partidas
    average_fitness = total_fitness / games_per_genome
    
    return genome_id, average_fitness

class EvolutionTrainer:
    """Entrenador principal para la evolución de IA Snake"""
    
    def __init__(self, config: TrainingConfig = None):
        self.config = config or TrainingConfig()
        
        # Crear directorio de guardado
        os.makedirs(self.config.save_directory, exist_ok=True)
        
        # Inicializar IA para obtener el número de parámetros
        sample_ai = create_optimized_ai_for_raspberry_pi()
        self.gene_count = sample_ai.get_parameter_count()
        
        print(f"Red neuronal: {sample_ai.get_network_info()}")
        print(f"Parámetros totales: {self.gene_count}")
        
        # Inicializar algoritmo genético
        self.genetic_algorithm = GeneticAlgorithm(
            population_size=self.config.population_size,
            gene_count=self.gene_count,
            mutation_rate=self.config.mutation_rate,
            mutation_strength=self.config.mutation_strength,
            crossover_rate=self.config.crossover_rate,
            species_threshold=self.config.species_threshold,
            max_stagnation=self.config.max_stagnation
        )
        
        # Estadísticas de entrenamiento
        self.fitness_history = []
        self.best_fitness_history = []
        self.species_count_history = []
        self.generation_times = []
        
        print(f"Iniciando entrenamiento con {self.config.population_size} individuos")
        print(f"Configuración: {self.config.max_workers} workers, {self.config.games_per_genome} juegos por genoma")
    
    def evaluate_population(self, population: List[Genome]) -> List[float]:
        """Evalúa toda la población"""
        fitness_scores = [0.0] * len(population)
        
        if self.config.use_multiprocessing and self.config.max_workers > 1:
            # Evaluación paralela
            args_list = [
                (genome, i, self.config.games_per_genome, self.config.max_steps_per_game)
                for i, genome in enumerate(population)
            ]
            
            with ProcessPoolExecutor(max_workers=self.config.max_workers) as executor:
                future_to_id = {
                    executor.submit(evaluate_genome, args): i 
                    for i, args in enumerate(args_list)
                }
                
                for future in as_completed(future_to_id):
                    try:
                        genome_id, fitness = future.result()
                        fitness_scores[genome_id] = fitness
                    except Exception as e:
                        print(f"Error evaluando genoma: {e}")
                        fitness_scores[future_to_id[future]] = 0.0
        else:
            # Evaluación secuencial
            for i, genome in enumerate(population):
                args = (genome, i, self.config.games_per_genome, self.config.max_steps_per_game)
                _, fitness = evaluate_genome(args)
                fitness_scores[i] = fitness
        
        return fitness_scores
    
    def save_best_genome(self, generation: int):
        """Guarda el mejor genoma actual"""
        if self.genetic_algorithm.best_genome is None:
            return
        
        best_genome_data = {
            'generation': generation,
            'fitness': self.genetic_algorithm.best_fitness,
            'genes': self.genetic_algorithm.best_genome.genes,
            'gene_count': len(self.genetic_algorithm.best_genome.genes),
            'network_info': create_optimized_ai_for_raspberry_pi().get_network_info()
        }
        
        filename = os.path.join(self.config.save_directory, f"best_genome_gen_{generation}.json")
        with open(filename, 'w') as f:
            json.dump(best_genome_data, f, indent=2)
        
        print(f"Mejor genoma guardado: {filename}")
    
    def save_training_stats(self):
        """Guarda estadísticas de entrenamiento"""
        stats = {
            'fitness_history': self.fitness_history,
            'best_fitness_history': self.best_fitness_history,
            'species_count_history': self.species_count_history,
            'generation_times': self.generation_times,
            'config': {
                'population_size': self.config.population_size,
                'mutation_rate': self.config.mutation_rate,
                'mutation_strength': self.config.mutation_strength,
                'crossover_rate': self.config.crossover_rate,
                'max_generations': self.config.max_generations,
                'games_per_genome': self.config.games_per_genome
            }
        }
        
        filename = os.path.join(self.config.save_directory, "training_stats.json")
        with open(filename, 'w') as f:
            json.dump(stats, f, indent=2)
    
    def plot_training_progress(self):
        """Dibuja gráficos del progreso de entrenamiento"""
        if not self.config.plot_stats or not self.fitness_history:
            return
        
        try:
            plt.figure(figsize=(12, 8))
            
            # Fitness a lo largo del tiempo
            plt.subplot(2, 2, 1)
            plt.plot(self.fitness_history, label='Fitness Promedio', alpha=0.7)
            plt.plot(self.best_fitness_history, label='Mejor Fitness', linewidth=2)
            plt.xlabel('Generación')
            plt.ylabel('Fitness')
            plt.title('Evolución del Fitness')
            plt.legend()
            plt.grid(True, alpha=0.3)
            
            # Número de especies
            plt.subplot(2, 2, 2)
            plt.plot(self.species_count_history, color='orange')
            plt.xlabel('Generación')
            plt.ylabel('Número de Especies')
            plt.title('Diversidad de Especies')
            plt.grid(True, alpha=0.3)
            
            # Tiempo por generación
            if self.generation_times:
                plt.subplot(2, 2, 3)
                plt.plot(self.generation_times, color='green')
                plt.xlabel('Generación')
                plt.ylabel('Tiempo (segundos)')
                plt.title('Tiempo por Generación')
                plt.grid(True, alpha=0.3)
            
            # Distribución de fitness actual
            if len(self.fitness_history) > 0:
                current_population = self.genetic_algorithm.population
                current_fitness = [genome.fitness for genome in current_population]
                
                plt.subplot(2, 2, 4)
                plt.hist(current_fitness, bins=20, alpha=0.7, color='purple')
                plt.xlabel('Fitness')
                plt.ylabel('Frecuencia')
                plt.title('Distribución de Fitness Actual')
                plt.grid(True, alpha=0.3)
            
            plt.tight_layout()
            
            # Guardar gráfico
            plot_filename = os.path.join(self.config.save_directory, "training_progress.png")
            plt.savefig(plot_filename, dpi=100, bbox_inches='tight')
            plt.show(block=False)
            plt.pause(0.1)
            
        except Exception as e:
            print(f"Error creando gráficos: {e}")
    
    def demonstrate_best(self):
        """Demuestra el mejor genoma jugando visualmente"""
        if self.genetic_algorithm.best_genome is None:
            print("No hay mejor genoma para demostrar")
            return
        
        print(f"Demostrando mejor genoma (Fitness: {self.genetic_algorithm.best_fitness:.2f})")
        
        # Crear IA y cargar mejor genoma
        ai = create_optimized_ai_for_raspberry_pi()
        ai.load_genome(self.genetic_algorithm.best_genome)
        
        # Crear juego visual
        game = SnakeGame(headless=False)
        
        running = True
        clock = pygame.time.Clock()
        
        while running and game.is_alive:
            # Manejar eventos
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        running = False
            
            # Obtener acción de la IA
            state = game.get_state()
            action = ai.get_action(state)
            
            # Ejecutar acción
            reward, game_over = game.step(action)
            
            # Renderizar
            game.render()
            clock.tick(10)  # Más lento para poder observar
            
            if game_over:
                break
        
        print(f"Demostración terminada. Puntuación: {game.score}, Pasos: {game.steps}")
        
        # Esperar un poco antes de cerrar
        if not running:
            pygame.time.wait(2000)
        
        game.close()
    
    def train(self):
        """Bucle principal de entrenamiento"""
        print("=== INICIANDO ENTRENAMIENTO ===")
        
        try:
            for generation in range(self.config.max_generations):
                start_time = time.time()
                
                print(f"\n--- Generación {generation + 1}/{self.config.max_generations} ---")
                
                # Evaluar población
                print("Evaluando población...")
                fitness_scores = self.evaluate_population(self.genetic_algorithm.population)
                
                # Evolucionar
                self.genetic_algorithm.evolve(fitness_scores)
                
                # Calcular estadísticas
                stats = self.genetic_algorithm.get_stats()
                generation_time = time.time() - start_time
                
                # Guardar estadísticas
                self.fitness_history.append(stats['average_fitness'])
                self.best_fitness_history.append(stats['best_fitness'])
                self.species_count_history.append(stats['species_count'])
                self.generation_times.append(generation_time)
                
                # Mostrar progreso
                print(f"Mejor fitness: {stats['best_fitness']:.2f}")
                print(f"Fitness promedio: {stats['average_fitness']:.2f}")
                print(f"Especies: {stats['species_count']}")
                print(f"Tiempo: {generation_time:.2f}s")
                
                # Guardar mejor genoma periódicamente
                if (generation + 1) % self.config.save_interval == 0:
                    self.save_best_genome(generation + 1)
                    self.save_training_stats()
                
                # Mostrar progreso gráfico
                if (generation + 1) % 5 == 0:
                    self.plot_training_progress()
                
                # Demostrar mejor genoma periódicamente
                if (generation + 1) % self.config.show_best_every == 0:
                    print("Presiona ESPACIO durante la demostración para continuar entrenamiento")
                    self.demonstrate_best()
                
                # Criterio de parada temprana
                if stats['best_fitness'] > 1000:  # Puntuación muy alta
                    print(f"¡Criterio de parada alcanzado! Fitness: {stats['best_fitness']}")
                    break
        
        except KeyboardInterrupt:
            print("\nEntrenamiento interrumpido por el usuario")
        
        finally:
            # Guardar resultados finales
            print("\nGuardando resultados finales...")
            self.save_best_genome(self.genetic_algorithm.generation)
            self.save_training_stats()
            self.plot_training_progress()
            
            print(f"Entrenamiento completado. Generaciones: {self.genetic_algorithm.generation}")
            print(f"Mejor fitness alcanzado: {self.genetic_algorithm.best_fitness:.2f}")

def load_best_genome(filepath: str) -> Optional[Genome]:
    """Carga el mejor genoma desde un archivo"""
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        genome = Genome(data['genes'])
        genome.fitness = data['fitness']
        
        print(f"Genoma cargado: Generación {data['generation']}, Fitness {data['fitness']:.2f}")
        return genome
    
    except Exception as e:
        print(f"Error cargando genoma: {e}")
        return None

if __name__ == "__main__":
    # Configuración para Raspberry Pi
    config = TrainingConfig()
    config.population_size = 80  # Reducido para mejor rendimiento
    config.max_generations = 500
    config.games_per_genome = 2
    config.use_multiprocessing = True
    
    # Crear y ejecutar entrenador
    trainer = EvolutionTrainer(config)
    trainer.train()