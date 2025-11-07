#!/usr/bin/env python3
"""
Entrenador Mejorado para Snake AI
===============================

Versión mejorada del sistema de entrenamiento que implementa las mejoras
identificadas para resolver el problema de estancamiento evolutivo.

Mejoras principales:
1. Sistema de recompensas más granular
2. Red neuronal con más información contextual
3. Parámetros genéticos optimizados
4. Mejor seguimiento de progreso
"""

import os
import time
import json
import numpy as np
from typing import List, Optional
from datetime import datetime

from snake_game import SnakeGame
from neural_network import create_optimized_ai_for_raspberry_pi
from genetic_algorithm import GeneticAlgorithm
from improved_training_system import get_improved_training_config
import matplotlib.pyplot as plt

class ImprovedEvolutionTrainer:
    """Entrenador mejorado con sistema de recompensas avanzado"""
    
    def __init__(self):
        # Cargar configuración mejorada
        self.config = get_improved_training_config()
        
        print("🧬 Iniciando Entrenador Mejorado")
        print("=" * 40)
        
        # Crear directorio de guardado
        os.makedirs("saved_models", exist_ok=True)
        
        # Inicializar IA para obtener parámetros
        sample_ai = create_optimized_ai_for_raspberry_pi()
        self.gene_count = sample_ai.get_parameter_count()
        
        print(f"🧠 Red neuronal: {sample_ai.get_network_info()}")
        print(f"🧬 Parámetros totales: {self.gene_count}")
        print(f"👥 Población: {self.config['population_size']}")
        print(f"🎯 Juegos por genoma: {self.config['games_per_genome']}")
        
        # Inicializar algoritmo genético mejorado
        self.genetic_algorithm = GeneticAlgorithm(
            population_size=self.config['population_size'],
            gene_count=self.gene_count,
            mutation_rate=self.config['mutation_rate'],
            mutation_strength=self.config['mutation_strength'],
            crossover_rate=self.config['crossover_rate'],
            species_threshold=self.config['species_threshold'],
            max_stagnation=self.config['max_stagnation']
        )
        
        # Estadísticas mejoradas
        self.generation_stats = []
        self.best_scores_per_generation = []
        self.fitness_history = []
        self.species_count_history = []
        self.food_eating_success_rate = []
        
        # Métricas de progreso
        self.last_improvement_generation = 0
        self.plateau_detection_window = 10
        self.adaptive_mutation_enabled = True
        
        print("✅ Entrenador mejorado inicializado")
    
    def evaluate_genome_improved(self, ai, games_to_play: int = None) -> dict:
        """Evalúa un genoma con métricas detalladas"""
        if games_to_play is None:
            games_to_play = self.config['games_per_genome']
        
        total_fitness = 0.0
        total_score = 0
        total_steps = 0
        foods_eaten = 0
        games_completed = 0
        max_score = 0
        
        for game_num in range(games_to_play):
            game = SnakeGame(headless=True)
            steps = 0
            
            while game.is_alive and steps < self.config['max_game_steps']:
                state = game.get_state()
                action = ai.get_action(state)
                reward, game_over = game.step(action)
                steps += 1
                
                if game_over:
                    break
            
            # Recopilar estadísticas
            game_fitness = game.get_fitness()
            total_fitness += game_fitness
            total_score += game.score
            total_steps += game.steps
            foods_eaten += game.score  # score = comidas comidas
            max_score = max(max_score, game.score)
            games_completed += 1
            
            game.close()
        
        # Calcular métricas promedio
        avg_fitness = total_fitness / games_completed if games_completed > 0 else 0
        avg_score = total_score / games_completed if games_completed > 0 else 0
        avg_steps = total_steps / games_completed if games_completed > 0 else 0
        food_success_rate = foods_eaten / games_completed if games_completed > 0 else 0
        
        return {
            'fitness': avg_fitness,
            'avg_score': avg_score,
            'avg_steps': avg_steps,
            'max_score': max_score,
            'food_success_rate': food_success_rate,
            'games_completed': games_completed
        }
    
    def evaluate_population_improved(self) -> List[float]:
        """Evalúa la población con el sistema mejorado"""
        fitness_scores = []
        population_stats = {
            'total_foods_eaten': 0,
            'total_games': 0,
            'successful_games': 0,
            'max_score_this_gen': 0
        }
        
        print(f"🔄 Evaluando población de {len(self.genetic_algorithm.population)} individuos...")
        
        for i, genome in enumerate(self.genetic_algorithm.population):
            # Crear IA temporal
            ai = create_optimized_ai_for_raspberry_pi()
            ai.load_genome(genome)
            
            # Evaluar con métricas detalladas
            results = self.evaluate_genome_improved(ai)
            
            fitness_scores.append(results['fitness'])
            
            # Actualizar estadísticas de población
            population_stats['total_foods_eaten'] += results['avg_score'] * results['games_completed']
            population_stats['total_games'] += results['games_completed']
            population_stats['max_score_this_gen'] = max(
                population_stats['max_score_this_gen'], 
                results['max_score']
            )
            
            if results['avg_score'] > 0:
                population_stats['successful_games'] += 1
            
            # Progreso visual cada 10 individuos
            if (i + 1) % 10 == 0:
                progress = (i + 1) / len(self.genetic_algorithm.population) * 100
                print(f"   📊 Progreso: {progress:.0f}% - Mejor fitness hasta ahora: {max(fitness_scores):.1f}")
        
        # Calcular estadísticas finales
        avg_foods_per_game = population_stats['total_foods_eaten'] / population_stats['total_games'] if population_stats['total_games'] > 0 else 0
        success_rate = population_stats['successful_games'] / len(self.genetic_algorithm.population) if len(self.genetic_algorithm.population) > 0 else 0
        
        print(f"   🍎 Comidas promedio por juego: {avg_foods_per_game:.2f}")
        print(f"   🎯 Tasa de éxito (score > 0): {success_rate:.1%}")
        print(f"   🏆 Mejor puntuación esta generación: {population_stats['max_score_this_gen']}")
        
        # Guardar para análisis
        self.food_eating_success_rate.append(success_rate)
        
        return fitness_scores
    
    def adaptive_mutation_adjustment(self):
        """Ajusta dinámicamente la tasa de mutación basada en el progreso"""
        if not self.adaptive_mutation_enabled:
            return
        
        current_gen = self.genetic_algorithm.generation
        generations_without_improvement = current_gen - self.last_improvement_generation
        
        # Si no hay mejora en varias generaciones, aumentar mutación
        if generations_without_improvement > 15:
            new_mutation_rate = min(0.4, self.genetic_algorithm.mutation_rate * 1.2)
            self.genetic_algorithm.mutation_rate = new_mutation_rate
            print(f"🔄 Aumentando mutación a {new_mutation_rate:.3f} (sin mejora por {generations_without_improvement} gen)")
        
        # Si hay mejora reciente, reducir mutación gradualmente
        elif generations_without_improvement < 5:
            new_mutation_rate = max(0.05, self.genetic_algorithm.mutation_rate * 0.95)
            self.genetic_algorithm.mutation_rate = new_mutation_rate
    
    def detect_plateau_and_diversify(self):
        """Detecta estancamiento y añade diversidad si es necesario"""
        if len(self.fitness_history) < self.plateau_detection_window:
            return
        
        # Verificar si el fitness se ha estancado
        recent_fitness = self.fitness_history[-self.plateau_detection_window:]
        fitness_variance = np.var(recent_fitness)
        
        if fitness_variance < 5.0:  # Muy poca variación
            print("🚨 Plateau detectado - Añadiendo diversidad genética")
            
            # Reemplazar 20% de la población con individuos aleatorios
            population_size = len(self.genetic_algorithm.population)
            individuals_to_replace = population_size // 5
            
            # Mantener los mejores, reemplazar los peores
            fitness_scores = [genome.fitness for genome in self.genetic_algorithm.population]
            sorted_indices = np.argsort(fitness_scores)
            
            for i in range(individuals_to_replace):
                worst_index = sorted_indices[i]
                # Crear nuevo individuo aleatorio
                from genetic_algorithm import Genome
                self.genetic_algorithm.population[worst_index] = Genome(gene_count=self.gene_count)
                print(f"   🔄 Reemplazado individuo {worst_index}")
    
    def train_generation(self) -> dict:
        """Entrena una generación con el sistema mejorado"""
        start_time = time.time()
        
        # Evaluar población
        fitness_scores = self.evaluate_population_improved()
        
        # Evolucionar
        self.genetic_algorithm.evolve(fitness_scores)
        
        # Obtener estadísticas
        stats = self.genetic_algorithm.get_stats()
        
        # Verificar mejora
        if stats['best_fitness'] > (self.fitness_history[-1] if self.fitness_history else 0):
            self.last_improvement_generation = stats['generation']
            print(f"🎉 ¡Nueva mejor fitness! {stats['best_fitness']:.1f}")
        
        # Guardar estadísticas
        self.fitness_history.append(stats['average_fitness'])
        self.species_count_history.append(stats['species_count'])
        self.best_scores_per_generation.append(stats['best_fitness'])
        
        generation_time = time.time() - start_time
        
        generation_stats = {
            **stats,
            'generation_time': generation_time,
            'mutation_rate': self.genetic_algorithm.mutation_rate,
            'food_success_rate': self.food_eating_success_rate[-1] if self.food_eating_success_rate else 0
        }
        
        self.generation_stats.append(generation_stats)
        
        # Ajustes adaptativos
        self.adaptive_mutation_adjustment()
        
        # Detectar y combatir estancamiento
        if stats['generation'] % 20 == 0:
            self.detect_plateau_and_diversify()
        
        return generation_stats
    
    def train_improved(self, max_generations: int = 200):
        """Ejecuta el entrenamiento mejorado"""
        print(f"\n🚀 Iniciando entrenamiento mejorado por {max_generations} generaciones")
        print("=" * 60)
        
        start_time = time.time()
        
        for generation in range(max_generations):
            gen_start = time.time()
            
            print(f"\n🧬 Generación {generation + 1}/{max_generations}")
            print("-" * 40)
            
            # Entrenar generación
            stats = self.train_generation()
            
            # Mostrar progreso
            gen_time = time.time() - gen_start
            
            print(f"⏱️  Tiempo: {gen_time:.1f}s")
            print(f"🎯 Mejor fitness: {stats['best_fitness']:.1f}")
            print(f"📊 Fitness promedio: {stats['average_fitness']:.1f}")
            print(f"🧬 Especies: {stats['species_count']}")
            print(f"🔄 Tasa mutación: {stats['mutation_rate']:.3f}")
            print(f"🍎 Éxito comida: {stats['food_success_rate']:.1%}")
            
            # Guardado periódico
            if (generation + 1) % 10 == 0:
                self.save_progress(generation + 1)
                print(f"💾 Progreso guardado")
            
            # Demostración periódica
            if (generation + 1) % 25 == 0:
                print(f"🎮 Ejecutando demostración...")
                self.demonstrate_best_quick()
        
        total_time = time.time() - start_time
        print(f"\n🏁 Entrenamiento completado en {total_time:.1f}s")
        print(f"🏆 Mejor fitness alcanzado: {max(self.best_scores_per_generation):.1f}")
        
        # Guardar resultados finales
        self.save_final_results()
        self.create_improvement_report()
    
    def demonstrate_best_quick(self):
        """Demostración rápida del mejor genoma"""
        if not self.genetic_algorithm.best_genome:
            print("❌ No hay mejor genoma disponible")
            return
        
        ai = create_optimized_ai_for_raspberry_pi()
        ai.load_genome(self.genetic_algorithm.best_genome)
        
        game = SnakeGame(headless=True)
        steps = 0
        
        while game.is_alive and steps < 200:
            state = game.get_state()
            action = ai.get_action(state)
            reward, game_over = game.step(action)
            steps += 1
            
            if game_over:
                break
        
        print(f"   🐍 Demo: Score {game.score}, Pasos {game.steps}, Fitness {game.get_fitness():.1f}")
        game.close()
    
    def save_progress(self, generation: int):
        """Guarda el progreso actual"""
        if self.genetic_algorithm.best_genome:
            # Guardar mejor genoma
            genome_data = {
                'generation': generation,
                'fitness': self.genetic_algorithm.best_fitness,
                'genes': self.genetic_algorithm.best_genome.genes
            }
            
            filename = f"saved_models/best_genome_improved_gen_{generation}.json"
            with open(filename, 'w') as f:
                json.dump(genome_data, f, indent=2)
        
        # Guardar estadísticas
        stats_data = {
            'generation': generation,
            'fitness_history': self.fitness_history,
            'species_count_history': self.species_count_history,
            'food_success_rate': self.food_eating_success_rate,
            'best_scores': self.best_scores_per_generation,
            'config': self.config
        }
        
        with open("saved_models/improved_training_stats.json", 'w') as f:
            json.dump(stats_data, f, indent=2)
    
    def save_final_results(self):
        """Guarda los resultados finales del entrenamiento"""
        final_data = {
            'training_completed': datetime.now().isoformat(),
            'total_generations': len(self.generation_stats),
            'best_fitness_achieved': max(self.best_scores_per_generation) if self.best_scores_per_generation else 0,
            'final_species_count': self.species_count_history[-1] if self.species_count_history else 0,
            'config_used': self.config,
            'generation_stats': self.generation_stats
        }
        
        with open("saved_models/improved_training_final_results.json", 'w') as f:
            json.dump(final_data, f, indent=2)
        
        print(f"💾 Resultados finales guardados")
    
    def create_improvement_report(self):
        """Crea un reporte de mejoras vs sistema anterior"""
        if not self.fitness_history:
            return
        
        print("\n📊 REPORTE DE MEJORAS")
        print("=" * 30)
        
        max_fitness = max(self.best_scores_per_generation)
        avg_final_fitness = np.mean(self.fitness_history[-10:]) if len(self.fitness_history) >= 10 else np.mean(self.fitness_history)
        final_success_rate = self.food_eating_success_rate[-1] if self.food_eating_success_rate else 0
        
        print(f"🏆 Mejor fitness alcanzado: {max_fitness:.1f}")
        print(f"📈 Fitness promedio final: {avg_final_fitness:.1f}")
        print(f"🍎 Tasa final de éxito comiendo: {final_success_rate:.1%}")
        print(f"🧬 Diversidad genética final: {self.species_count_history[-1] if self.species_count_history else 0} especies")
        
        # Análisis de mejora
        if len(self.fitness_history) > 50:
            early_avg = np.mean(self.fitness_history[:10])
            late_avg = np.mean(self.fitness_history[-10:])
            improvement = ((late_avg - early_avg) / early_avg) * 100 if early_avg > 0 else 0
            print(f"📊 Mejora total: {improvement:.1f}%")
        
        print(f"⏰ Última mejora en generación: {self.last_improvement_generation}")

def main():
    """Función principal para ejecutar el entrenador mejorado"""
    print("🧬🔬 Snake AI - Entrenador Mejorado")
    print("==================================")
    
    trainer = ImprovedEvolutionTrainer()
    
    try:
        trainer.train_improved(max_generations=100)
    except KeyboardInterrupt:
        print("\n🛑 Entrenamiento interrumpido por el usuario")
        trainer.save_progress(len(trainer.fitness_history))
    except Exception as e:
        print(f"❌ Error durante entrenamiento: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n🎉 ¡Entrenamiento mejorado completado!")

if __name__ == "__main__":
    main()