import random
import numpy as np
from typing import List, Tuple, Optional
import copy

class Genome:
    """Representa un genoma que codifica los pesos de una red neuronal"""
    
    def __init__(self, genes: Optional[List[float]] = None, gene_count: int = 0):
        if genes is not None:
            self.genes = genes.copy()
        else:
            # Inicializar genes aleatoriamente
            self.genes = [random.uniform(-1, 1) for _ in range(gene_count)]
        
        self.fitness = 0.0
        self.adjusted_fitness = 0.0
        self.species_id = 0
    
    def mutate(self, mutation_rate: float = 0.1, mutation_strength: float = 0.2):
        """Aplica mutación a los genes"""
        for i in range(len(self.genes)):
            if random.random() < mutation_rate:
                # Mutación gaussiana
                self.genes[i] += random.gauss(0, mutation_strength)
                # Mantener valores en rango [-1, 1]
                self.genes[i] = max(-1, min(1, self.genes[i]))
    
    def crossover(self, other: 'Genome') -> 'Genome':
        """Crea un hijo mediante cruzamiento con otro genoma"""
        child_genes = []
        
        for i in range(len(self.genes)):
            # Cruzamiento uniforme
            if random.random() < 0.5:
                child_genes.append(self.genes[i])
            else:
                child_genes.append(other.genes[i])
        
        return Genome(child_genes)
    
    def copy(self) -> 'Genome':
        """Crea una copia del genoma"""
        new_genome = Genome(self.genes)
        new_genome.fitness = self.fitness
        new_genome.adjusted_fitness = self.adjusted_fitness
        new_genome.species_id = self.species_id
        return new_genome
    
    def distance(self, other: 'Genome') -> float:
        """Calcula la distancia genética con otro genoma"""
        if len(self.genes) != len(other.genes):
            return float('inf')
        
        total_diff = sum(abs(a - b) for a, b in zip(self.genes, other.genes))
        return total_diff / len(self.genes)

class Species:
    """Representa una especie en el algoritmo genético"""
    
    def __init__(self, representative: Genome):
        self.representative = representative.copy()
        self.members: List[Genome] = []
        self.average_fitness = 0.0
        self.stagnation_counter = 0
        self.best_fitness = 0.0
        self.id = random.randint(0, 1000000)
    
    def add_member(self, genome: Genome):
        """Añade un miembro a la especie"""
        genome.species_id = self.id
        self.members.append(genome)
    
    def calculate_average_fitness(self):
        """Calcula la fitness promedio de la especie"""
        if not self.members:
            self.average_fitness = 0.0
            return
        
        total_fitness = sum(member.fitness for member in self.members)
        self.average_fitness = total_fitness / len(self.members)
        
        # Verificar si hay mejora
        current_best = max(member.fitness for member in self.members)
        if current_best > self.best_fitness:
            self.best_fitness = current_best
            self.stagnation_counter = 0
        else:
            self.stagnation_counter += 1
    
    def select_parent(self) -> Genome:
        """Selecciona un padre para reproducción mediante torneo"""
        tournament_size = min(5, len(self.members))
        tournament = random.sample(self.members, tournament_size)
        return max(tournament, key=lambda x: x.fitness)
    
    def cull_species(self, survival_rate: float = 0.5):
        """Elimina los miembros menos aptos de la especie"""
        if len(self.members) <= 2:
            return
        
        self.members.sort(key=lambda x: x.fitness, reverse=True)
        survivors = int(len(self.members) * survival_rate)
        survivors = max(1, survivors)  # Al menos un superviviente
        self.members = self.members[:survivors]

class GeneticAlgorithm:
    """Algoritmo genético para evolucionar poblaciones de genomas"""
    
    def __init__(self, 
                 population_size: int = 150,
                 gene_count: int = 100,
                 mutation_rate: float = 0.1,
                 mutation_strength: float = 0.2,
                 crossover_rate: float = 0.8,
                 species_threshold: float = 3.0,
                 max_stagnation: int = 15):
        
        self.population_size = population_size
        self.gene_count = gene_count
        self.mutation_rate = mutation_rate
        self.mutation_strength = mutation_strength
        self.crossover_rate = crossover_rate
        self.species_threshold = species_threshold
        self.max_stagnation = max_stagnation
        
        # Inicializar población
        self.population: List[Genome] = []
        self.species: List[Species] = []
        self.generation = 0
        self.best_genome: Optional[Genome] = None
        self.best_fitness = 0.0
        
        self._initialize_population()
    
    def _initialize_population(self):
        """Inicializa la población inicial"""
        self.population = [Genome(gene_count=self.gene_count) for _ in range(self.population_size)]
    
    def speciate(self):
        """Divide la población en especies"""
        # Limpiar especies existentes
        for species in self.species:
            species.members.clear()
        
        # Asignar cada genoma a una especie
        for genome in self.population:
            assigned = False
            
            for species in self.species:
                if genome.distance(species.representative) < self.species_threshold:
                    species.add_member(genome)
                    assigned = True
                    break
            
            # Si no encaja en ninguna especie existente, crear una nueva
            if not assigned:
                new_species = Species(genome)
                new_species.add_member(genome)
                self.species.append(new_species)
        
        # Eliminar especies vacías
        self.species = [s for s in self.species if s.members]
        
        # Calcular fitness promedio para cada especie
        for species in self.species:
            species.calculate_average_fitness()
    
    def calculate_adjusted_fitness(self):
        """Calcula la fitness ajustada para cada genoma (sharing)"""
        for species in self.species:
            species_size = len(species.members)
            for member in species.members:
                # Fitness compartida - divide por el tamaño de la especie
                member.adjusted_fitness = member.fitness / species_size
    
    def eliminate_weak_species(self):
        """Elimina especies que han estado estancadas demasiado tiempo"""
        self.species = [s for s in self.species if s.stagnation_counter < self.max_stagnation]
        
        # Asegurar que quede al menos una especie
        if not self.species and self.population:
            best_genome = max(self.population, key=lambda x: x.fitness)
            new_species = Species(best_genome)
            new_species.add_member(best_genome)
            self.species = [new_species]
    
    def reproduce(self) -> List[Genome]:
        """Crea la nueva generación mediante reproducción"""
        new_population = []
        
        # Calcular número total de offspring por especie
        total_adjusted_fitness = sum(s.average_fitness for s in self.species)
        
        if total_adjusted_fitness == 0:
            # Si todas las especies tienen fitness 0, distribuir uniformemente
            offspring_per_species = self.population_size // len(self.species)
            remainder = self.population_size % len(self.species)
        else:
            offspring_per_species = 0
            remainder = 0
        
        for i, species in enumerate(self.species):
            if total_adjusted_fitness > 0:
                # Calcular offspring basado en fitness
                offspring_count = int((species.average_fitness / total_adjusted_fitness) * self.population_size)
            else:
                offspring_count = offspring_per_species
                if i < remainder:
                    offspring_count += 1
            
            # Asegurar al menos 1 offspring para especies no extintas
            offspring_count = max(1, offspring_count)
            
            # Seleccionar a los mejores para sobrevivir
            species.cull_species()
            
            # Añadir el mejor de la especie (elitismo)
            if species.members:
                best_in_species = max(species.members, key=lambda x: x.fitness)
                new_population.append(best_in_species.copy())
                offspring_count -= 1
            
            # Generar offspring
            for _ in range(offspring_count):
                if len(species.members) >= 2 and random.random() < self.crossover_rate:
                    # Cruzamiento
                    parent1 = species.select_parent()
                    parent2 = species.select_parent()
                    child = parent1.crossover(parent2)
                else:
                    # Clonación con mutación
                    if species.members:
                        parent = species.select_parent()
                        child = parent.copy()
                    else:
                        child = Genome(gene_count=self.gene_count)
                
                # Aplicar mutación
                child.mutate(self.mutation_rate, self.mutation_strength)
                new_population.append(child)
        
        # Ajustar tamaño de población si es necesario
        while len(new_population) < self.population_size:
            # Añadir genomas aleatorios
            new_population.append(Genome(gene_count=self.gene_count))
        
        if len(new_population) > self.population_size:
            new_population = new_population[:self.population_size]
        
        return new_population
    
    def evolve(self, fitness_scores: List[float]) -> List[Genome]:
        """Evoluciona la población una generación"""
        # Asignar fitness scores
        for genome, fitness in zip(self.population, fitness_scores):
            genome.fitness = fitness
        
        # Actualizar mejor genoma
        current_best = max(self.population, key=lambda x: x.fitness)
        if current_best.fitness > self.best_fitness:
            self.best_fitness = current_best.fitness
            self.best_genome = current_best.copy()
        
        # Especiación
        self.speciate()
        
        # Calcular fitness ajustada
        self.calculate_adjusted_fitness()
        
        # Eliminar especies débiles
        self.eliminate_weak_species()
        
        # Reproducir
        self.population = self.reproduce()
        
        self.generation += 1
        
        return self.population
    
    def get_stats(self) -> dict:
        """Obtiene estadísticas de la población actual"""
        if not self.population:
            return {}
        
        fitness_scores = [genome.fitness for genome in self.population]
        
        return {
            'generation': self.generation,
            'population_size': len(self.population),
            'species_count': len(self.species),
            'best_fitness': self.best_fitness,
            'average_fitness': np.mean(fitness_scores),
            'min_fitness': min(fitness_scores),
            'max_fitness': max(fitness_scores),
            'stagnant_species': sum(1 for s in self.species if s.stagnation_counter > 5)
        }