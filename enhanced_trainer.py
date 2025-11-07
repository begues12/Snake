"""
Entrenamiento con visualización de consola mejorada y demos visuales
"""
import time
import os
import sys
from trainer import EvolutionTrainer, TrainingConfig
from neural_network import create_optimized_ai_for_raspberry_pi
from snake_game import SnakeGame
import pygame

class EnhancedConsoleTrainer(EvolutionTrainer):
    """Entrenador con mejor visualización en consola y demos periódicas"""
    
    def __init__(self, config: TrainingConfig = None):
        super().__init__(config)
        self.demo_interval = 5  # Mostrar demo cada N generaciones
        
    def clear_screen(self):
        """Limpia la pantalla de la consola"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def print_progress_bar(self, current: int, total: int, length: int = 50):
        """Imprime una barra de progreso"""
        percent = (current / total) * 100
        filled_length = int(length * current // total)
        bar = '█' * filled_length + '-' * (length - filled_length)
        return f'|{bar}| {percent:.1f}% ({current}/{total})'
    
    def show_generation_header(self, generation: int):
        """Muestra cabecera de generación con estilo"""
        print("\n" + "="*80)
        print(f"🧬 GENERACIÓN {generation}/{self.config.max_generations} 🧬".center(80))
        print("="*80)
    
    def show_evaluation_progress(self, evaluated: int, total: int):
        """Muestra progreso de evaluación"""
        progress_bar = self.print_progress_bar(evaluated, total)
        print(f"\r🧠 Evaluando población: {progress_bar}", end='', flush=True)
    
    def evaluate_population(self, population):
        """Evalúa población con progreso visual mejorado"""
        fitness_scores = [0.0] * len(population)
        total_individuals = len(population)
        
        print(f"\n🔍 Iniciando evaluación de {total_individuals} individuos...")
        
        if self.config.use_multiprocessing and self.config.max_workers > 1:
            # Evaluación paralela con progreso
            from concurrent.futures import ProcessPoolExecutor, as_completed
            from trainer import evaluate_genome
            
            args_list = [
                (genome, i, self.config.games_per_genome, self.config.max_steps_per_game)
                for i, genome in enumerate(population)
            ]
            
            completed = 0
            with ProcessPoolExecutor(max_workers=self.config.max_workers) as executor:
                future_to_id = {
                    executor.submit(evaluate_genome, args): i 
                    for i, args in enumerate(args_list)
                }
                
                for future in as_completed(future_to_id):
                    try:
                        genome_id, fitness = future.result()
                        fitness_scores[genome_id] = fitness
                        completed += 1
                        self.show_evaluation_progress(completed, total_individuals)
                    except Exception as e:
                        completed += 1
                        fitness_scores[future_to_id[future]] = 0.0
                        self.show_evaluation_progress(completed, total_individuals)
        else:
            # Evaluación secuencial con progreso
            for i, genome in enumerate(population):
                fitness_scores[i] = self._evaluate_single_genome(genome)
                self.show_evaluation_progress(i + 1, total_individuals)
        
        print("\n✅ Evaluación completada!")
        return fitness_scores
    
    def _evaluate_single_genome(self, genome):
        """Evalúa un solo genoma"""
        ai = create_optimized_ai_for_raspberry_pi()
        ai.load_genome(genome)
        
        total_fitness = 0.0
        for _ in range(self.config.games_per_genome):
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
        
        return total_fitness / self.config.games_per_genome
    
    def show_generation_results(self, stats: dict, generation_time: float):
        """Muestra resultados de la generación"""
        print(f"\n📊 RESULTADOS DE LA GENERACIÓN:")
        print(f"   🏆 Mejor Fitness: {stats['best_fitness']:.2f}")
        print(f"   📈 Fitness Promedio: {stats['average_fitness']:.2f}")
        print(f"   📉 Fitness Mínimo: {stats['min_fitness']:.2f}")
        print(f"   🌟 Especies: {stats['species_count']}")
        print(f"   ⏱️  Tiempo: {generation_time:.2f}s")
        
        # Barra de progreso del mejor fitness (asumiendo max 1000)
        fitness_bar = self.print_progress_bar(int(stats['best_fitness']), 1000, 40)
        print(f"   🎯 Progreso: {fitness_bar}")
    
    def run_visual_demo(self, generation: int):
        """Ejecuta una demostración visual del mejor genoma"""
        if self.genetic_algorithm.best_genome is None:
            return
        
        print(f"\n🎮 DEMOSTRACIÓN DEL MEJOR GENOMA (Generación {generation})")
        print("   Presiona ESPACIO para saltar la demo, ESC para salir del entrenamiento")
        
        try:
            # Crear IA con mejor genoma
            ai = create_optimized_ai_for_raspberry_pi()
            ai.load_genome(self.genetic_algorithm.best_genome)
            
            # Crear juego visual
            game = SnakeGame(headless=False)
            
            running = True
            steps_shown = 0
            max_demo_steps = 200  # Máximo pasos para la demo
            
            while running and game.is_alive and steps_shown < max_demo_steps:
                # Manejar eventos
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_SPACE:
                            running = False  # Saltar demo
                        elif event.key == pygame.K_ESCAPE:
                            game.close()
                            return "exit"  # Señal para salir del entrenamiento
                
                # IA juega
                state = game.get_state()
                action = ai.get_action(state)
                reward, game_over = game.step(action)
                
                # Renderizar
                game.render()
                
                steps_shown += 1
                
                if game_over:
                    print(f"   🏁 Demo terminada - Puntuación: {game.score}, Pasos: {game.steps}")
                    time.sleep(2)  # Mostrar resultado
                    break
            
            game.close()
            
            if running and steps_shown >= max_demo_steps:
                print(f"   ⏰ Demo limitada a {max_demo_steps} pasos")
            
        except Exception as e:
            print(f"   ❌ Error en demo: {e}")
        
        return "continue"
    
    def train(self):
        """Bucle principal de entrenamiento mejorado"""
        self.clear_screen()
        print("🐍 SNAKE AI - ENTRENAMIENTO CON ALGORITMOS GENÉTICOS 🧬")
        print("="*80)
        print(f"Población: {self.config.population_size} | Generaciones: {self.config.max_generations}")
        print(f"Workers: {self.config.max_workers} | Juegos por genoma: {self.config.games_per_genome}")
        print("="*80)
        
        try:
            for generation in range(self.config.max_generations):
                self.show_generation_header(generation + 1)
                start_time = time.time()
                
                # Evaluar población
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
                
                # Mostrar resultados
                self.show_generation_results(stats, generation_time)
                
                # Guardar periódicamente
                if (generation + 1) % self.config.save_interval == 0:
                    print(f"\n💾 Guardando modelo (generación {generation + 1})...")
                    self.save_best_genome(generation + 1)
                    self.save_training_stats()
                
                # Demo visual periódica
                if (generation + 1) % self.demo_interval == 0:
                    result = self.run_visual_demo(generation + 1)
                    if result == "exit":
                        print("\n👋 Saliendo del entrenamiento por petición del usuario")
                        break
                
                # Criterio de parada
                if stats['best_fitness'] > 1000:
                    print(f"\n🎉 ¡OBJETIVO ALCANZADO! Fitness: {stats['best_fitness']:.2f}")
                    break
                
                # Pequeña pausa entre generaciones
                time.sleep(0.5)
        
        except KeyboardInterrupt:
            print("\n⚠️  Entrenamiento interrumpido por el usuario")
        
        finally:
            # Guardar resultados finales
            print("\n💾 Guardando resultados finales...")
            self.save_best_genome(self.genetic_algorithm.generation)
            self.save_training_stats()
            
            # Estadísticas finales
            print("\n" + "="*80)
            print("📋 ENTRENAMIENTO COMPLETADO")
            print("="*80)
            print(f"🏁 Generaciones completadas: {self.genetic_algorithm.generation}")
            print(f"🏆 Mejor fitness alcanzado: {self.genetic_algorithm.best_fitness:.2f}")
            
            if self.fitness_history:
                avg_improvement = (self.fitness_history[-1] - self.fitness_history[0]) if len(self.fitness_history) > 1 else 0
                print(f"📈 Mejora promedio: {avg_improvement:.2f}")
            
            if self.generation_times:
                avg_time = sum(self.generation_times) / len(self.generation_times)
                print(f"⏱️  Tiempo promedio por generación: {avg_time:.2f}s")
            
            print("="*80)

def run_enhanced_training(population_size: int = 50, generations: int = 100, demo_every: int = 5):
    """Ejecuta entrenamiento mejorado"""
    config = TrainingConfig()
    config.population_size = population_size
    config.max_generations = generations
    config.games_per_genome = 2
    config.use_multiprocessing = True
    config.max_workers = 2
    config.save_interval = 10
    config.show_best_every = demo_every
    
    trainer = EnhancedConsoleTrainer(config)
    trainer.demo_interval = demo_every
    trainer.train()

if __name__ == "__main__":
    run_enhanced_training()