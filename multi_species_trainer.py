import numpy as np
import time
import threading
from typing import List, Dict, Optional
from concurrent.futures import ThreadPoolExecutor
import json
import os

from multi_species_game import MultiSpeciesGame, MultiSpeciesGameConfig
from neural_network import SnakeAI, create_multi_species_ai
from genetic_algorithm import GeneticAlgorithm, Genome

class MultiSpeciesTrainer:
    """Entrenador para múltiples especies compitiendo evolutivamente"""
    
    def __init__(self, config: MultiSpeciesGameConfig = None):
        self.config = config or MultiSpeciesGameConfig()
        
        # Crear algoritmos genéticos separados para cada especie
        self.genetic_algorithms = {}
        self.best_genomes = {}
        self.generation_stats = {}
        
        # Obtener parámetros de la red neuronal
        sample_ai = create_multi_species_ai()
        self.gene_count = sample_ai.get_parameter_count()
        
        # Inicializar cada especie
        for species in self.config.SPECIES:
            self.genetic_algorithms[species.name] = GeneticAlgorithm(
                population_size=species.population_size,
                gene_count=self.gene_count,
                mutation_rate=0.15,
                mutation_strength=0.3,
                crossover_rate=0.7,
                species_threshold=2.0,
                max_stagnation=20
            )
            
            self.best_genomes[species.name] = None
            self.generation_stats[species.name] = {
                'generation': 0,
                'best_fitness': 0.0,
                'avg_fitness': 0.0,
                'species_count': 1,
                'wins': 0,
                'foods_eaten': 0,
                'kills': 0
            }
        
        print(f"🧬 Sistema multi-especie inicializado:")
        print(f"   - {len(self.config.SPECIES)} especies")
        print(f"   - {sum(s.population_size for s in self.config.SPECIES)} individuos totales")
        print(f"   - {self.gene_count} genes por individuo")
    
    def evaluate_generation(self, generation: int) -> Dict[str, List[float]]:
        """Evalúa una generación completa con todas las especies compitiendo"""
        print(f"\n🏟️ === GENERACIÓN {generation} - BATALLA MULTI-ESPECIE ===")
        
        species_fitness = {species.name: [] for species in self.config.SPECIES}
        battles_played = 0
        total_battles = 50  # Número de batallas por generación
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = []
            
            for battle in range(total_battles):
                future = executor.submit(self._run_battle, battle, generation)
                futures.append(future)
            
            for future in futures:
                try:
                    battle_results = future.result(timeout=60)  # 60 segundos timeout
                    battles_played += 1
                    
                    # Acumular fitness de esta batalla
                    for species_name, fitness_list in battle_results.items():
                        species_fitness[species_name].extend(fitness_list)
                    
                    if battles_played % 10 == 0:
                        print(f"   ⚔️ Batallas completadas: {battles_played}/{total_battles}")
                        
                except Exception as e:
                    print(f"❌ Error en batalla: {e}")
        
        print(f"🏁 Batallas completadas: {battles_played}")
        return species_fitness
    
    def _run_battle(self, battle_id: int, generation: int) -> Dict[str, List[float]]:
        """Ejecuta una batalla individual entre todas las especies"""
        game = MultiSpeciesGame(self.config, headless=True)
        
        # Seleccionar individuos aleatorios de cada especie para esta batalla
        battle_snakes = []
        species_participants = {}
        snake_to_species = {}  # Mapeo de serpiente a especie
        
        for species_idx, species in enumerate(self.config.SPECIES):
            species_name = species.name
            population = self.genetic_algorithms[species_name].population
            
            # Seleccionar algunos individuos de esta especie
            participants_count = min(3, len(population))  # Máximo 3 por especie por batalla
            selected_individuals = np.random.choice(population, participants_count, replace=False)
            
            species_participants[species_name] = []
            
            for individual in selected_individuals:
                snake = game.add_snake(species_idx, individual)
                battle_snakes.append(snake)
                species_participants[species_name].append(snake)
                snake_to_species[snake] = species_name
        
        # Ejecutar la batalla
        battle_steps = 0
        max_battle_steps = 1500
        
        while battle_steps < max_battle_steps:
            # Obtener acciones de todas las serpientes
            actions = {}
            
            for i, snake in enumerate(battle_snakes):
                if snake.is_alive:
                    # Crear IA temporal para este individuo
                    ai = create_multi_species_ai()
                    ai.load_genome(snake.ai_genome)
                    
                    # Obtener estado y acción
                    state = snake.get_state(game.food_positions, battle_snakes)
                    action = ai.get_action(state)
                    actions[i] = action
            
            # Ejecutar paso
            game_over = game.step_all_snakes(actions)
            battle_steps += 1
            
            if game_over:
                break
        
        # Calcular fitness para cada especie
        species_fitness = {}
        
        for species_name, snakes in species_participants.items():
            fitness_values = []
            
            for snake in snakes:
                fitness = snake.get_fitness()
                
                # Bonus por ser de las últimas en morir
                alive_snakes = [s for s in battle_snakes if s.is_alive]
                if snake.is_alive:
                    fitness += 1000  # Gran bonus por sobrevivir
                elif len(alive_snakes) <= 2:
                    fitness += 500  # Bonus por estar entre los últimos
                
                # Bonus competitivo por rendimiento relativo
                avg_foods = sum(s.foods_eaten for s in battle_snakes) / len(battle_snakes)
                if snake.foods_eaten > avg_foods:
                    fitness += (snake.foods_eaten - avg_foods) * 200
                
                fitness_values.append(fitness)
            
            species_fitness[species_name] = fitness_values
        
        game.close()
        return species_fitness
    
    def evolve_species(self, species_fitness: Dict[str, List[float]]):
        """Evoluciona cada especie por separado"""
        
        for species in self.config.SPECIES:
            species_name = species.name
            
            if species_name not in species_fitness or not species_fitness[species_name]:
                continue
            
            fitness_values = species_fitness[species_name]
            
            # Evolucionar esta especie
            self.genetic_algorithms[species_name].evolve(fitness_values)
            
            # Actualizar estadísticas
            stats = self.genetic_algorithms[species_name].get_stats()
            self.generation_stats[species_name].update({
                'generation': self.generation_stats[species_name]['generation'] + 1,
                'best_fitness': stats['best_fitness'],
                'avg_fitness': stats['average_fitness'],
                'species_count': stats['species_count']
            })
            
            # Guardar mejor genoma
            if self.genetic_algorithms[species_name].best_genome:
                self.best_genomes[species_name] = self.genetic_algorithms[species_name].best_genome
    
    def print_generation_stats(self, generation: int):
        """Imprime estadísticas de la generación"""
        print(f"\n📊 === ESTADÍSTICAS GENERACIÓN {generation} ===")
        
        # Encontrar la especie líder
        best_species = max(self.generation_stats.keys(), 
                          key=lambda s: self.generation_stats[s]['best_fitness'])
        
        for species in self.config.SPECIES:
            species_name = species.name
            stats = self.generation_stats[species_name]
            
            status_icon = "👑" if species_name == best_species else "🐍"
            
            print(f"{status_icon} {species_name}:")
            print(f"   🏆 Mejor fitness: {stats['best_fitness']:.1f}")
            print(f"   📈 Fitness promedio: {stats['avg_fitness']:.1f}")
            print(f"   🧬 Especies: {stats['species_count']}")
            print(f"   🍎 Comidas totales: {stats.get('foods_eaten', 0)}")
            print(f"   ⚔️ Kills totales: {stats.get('kills', 0)}")
        
        print(f"\n🏆 Especie líder: {best_species}")
    
    def run_training(self, max_generations: int = 1000):
        """Ejecuta el entrenamiento multi-especie"""
        print("🚀 INICIANDO ENTRENAMIENTO MULTI-ESPECIE")
        print("=" * 50)
        
        start_time = time.time()
        
        for generation in range(max_generations):
            generation_start = time.time()
            
            # Evaluar todas las especies compitiendo
            species_fitness = self.evaluate_generation(generation)
            
            # Evolucionar cada especie
            self.evolve_species(species_fitness)
            
            # Mostrar estadísticas
            self.print_generation_stats(generation)
            
            generation_time = time.time() - generation_start
            print(f"⏱️ Tiempo de generación: {generation_time:.1f}s")
            
            # Guardar progreso cada 10 generaciones
            if generation % 10 == 0:
                self.save_progress(generation)
            
            # Demostración visual cada 25 generaciones
            if generation % 25 == 0:
                print(f"\n🎮 Ejecutando demostración visual...")
                self.run_visual_demo()
            
            print("-" * 50)
        
        total_time = time.time() - start_time
        print(f"\n🏁 ENTRENAMIENTO COMPLETADO")
        print(f"⏱️ Tiempo total: {total_time/60:.1f} minutos")
        
        # Mostrar resultados finales
        self.show_final_results()
    
    def run_visual_demo(self):
        """Ejecuta una demostración visual con los mejores de cada especie"""
        print("🎥 Iniciando demostración visual...")
        
        game = MultiSpeciesGame(self.config, headless=False)
        
        # Agregar el mejor individuo de cada especie
        demo_snakes = []
        for species in self.config.SPECIES:
            if self.best_genomes[species.name]:
                snake = game.add_snake(self.config.SPECIES.index(species), self.best_genomes[species.name])
                demo_snakes.append(snake)
        
        # Ejecutar demostración
        steps = 0
        max_demo_steps = 2000
        
        while steps < max_demo_steps:
            # Procesar eventos de pygame
            import pygame
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    game.close()
                    return
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        game.close()
                        return
            
            # Obtener acciones
            actions = {}
            for i, snake in enumerate(demo_snakes):
                if snake.is_alive:
                    ai = create_multi_species_ai()
                    ai.load_genome(snake.ai_genome)
                    state = snake.get_state(game.food_positions, demo_snakes)
                    action = ai.get_action(state)
                    actions[i] = action
            
            # Ejecutar paso
            game_over = game.step_all_snakes(actions)
            game.render()
            
            steps += 1
            
            if game_over:
                break
        
        # Mostrar resultados de la demo
        alive_species = [s.species_config.name for s in demo_snakes if s.is_alive]
        if alive_species:
            print(f"🏆 Ganador de la demo: {alive_species[0]}")
        
        time.sleep(3)  # Pausa para ver resultados
        game.close()
    
    def save_progress(self, generation: int):
        """Guarda el progreso del entrenamiento"""
        try:
            os.makedirs("saved_models", exist_ok=True)
            
            progress_data = {
                'generation': generation,
                'species_stats': self.generation_stats,
                'best_genomes': {name: genome.to_dict() if genome else None 
                               for name, genome in self.best_genomes.items()}
            }
            
            with open(f"saved_models/multi_species_progress_gen_{generation}.json", 'w') as f:
                json.dump(progress_data, f, indent=2, default=str)
            
            print(f"💾 Progreso guardado (Generación {generation})")
            
        except Exception as e:
            print(f"❌ Error guardando progreso: {e}")
    
    def show_final_results(self):
        """Muestra los resultados finales del entrenamiento"""
        print("\n🏆 === RESULTADOS FINALES ===")
        
        # Ordenar especies por fitness
        species_ranking = sorted(
            self.generation_stats.items(),
            key=lambda x: x[1]['best_fitness'],
            reverse=True
        )
        
        print("\n🥇 RANKING FINAL:")
        for i, (species_name, stats) in enumerate(species_ranking):
            medal = ["🥇", "🥈", "🥉", "4️⃣"][min(i, 3)]
            print(f"{medal} {species_name}: {stats['best_fitness']:.1f} fitness")
        
        print(f"\n🎉 ¡La especie {species_ranking[0][0]} es la GANADORA!")

def main():
    """Función principal"""
    print("🐍 Snake AI - Batalla Multi-Especie")
    print("=" * 40)
    
    # Configuración
    config = MultiSpeciesGameConfig()
    trainer = MultiSpeciesTrainer(config)
    
    try:
        # Ejecutar entrenamiento
        trainer.run_training(max_generations=200)
        
    except KeyboardInterrupt:
        print("\n🛑 Entrenamiento interrumpido por el usuario")
        trainer.show_final_results()
    
    except Exception as e:
        print(f"❌ Error durante el entrenamiento: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()