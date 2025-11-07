import pygame
import random
import math
from enum import Enum
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass

class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

@dataclass
class SpeciesConfig:
    """Configuración para cada especie de serpiente"""
    name: str
    color: Tuple[int, int, int]
    secondary_color: Tuple[int, int, int]  # Color para la cabeza
    population_size: int = 10

class MultiSpeciesGameConfig:
    """Configuración para el juego multi-especie"""
    WINDOW_WIDTH = 800  # Más grande para mostrar múltiples serpientes
    WINDOW_HEIGHT = 600
    GRID_SIZE = 10  # Más pequeño para más espacio
    GRID_WIDTH = WINDOW_WIDTH // GRID_SIZE
    GRID_HEIGHT = WINDOW_HEIGHT // GRID_SIZE
    
    # Colores base
    BLACK = (0, 0, 0)
    WHITE = (255, 255, 255)
    RED = (255, 0, 0)
    
    # Configuración de juego
    FPS = 10
    MAX_STEPS_WITHOUT_FOOD = 300
    FOODS_COUNT = 8  # Múltiples comidas para competir
    
    # Species configurations
    SPECIES = [
        SpeciesConfig("Roja", (255, 100, 100), (255, 0, 0)),      # Roja
        SpeciesConfig("Azul", (100, 100, 255), (0, 0, 255)),      # Azul  
        SpeciesConfig("Verde", (100, 255, 100), (0, 255, 0)),     # Verde
        SpeciesConfig("Amarilla", (255, 255, 100), (255, 255, 0)) # Amarilla
    ]

class MultiSpeciesSnake:
    """Una serpiente de una especie específica"""
    
    def __init__(self, species_id: int, config: MultiSpeciesGameConfig, ai_genome=None):
        self.species_id = species_id
        self.config = config
        self.species_config = config.SPECIES[species_id]
        self.ai_genome = ai_genome
        
        # Estado de la serpiente
        self.reset()
        
        # Estadísticas de rendimiento
        self.foods_eaten = 0
        self.total_steps = 0
        self.kills = 0  # Serpientes que eliminó por colisión
        self.generation_fitness = 0.0
    
    def reset(self):
        """Reinicia la serpiente en una posición aleatoria"""
        # Posición inicial aleatoria
        start_x = random.randint(5, self.config.GRID_WIDTH - 5)
        start_y = random.randint(5, self.config.GRID_HEIGHT - 5)
        
        self.snake = [(start_x, start_y)]
        self.direction = random.choice(list(Direction))
        self.is_alive = True
        self.steps_without_food = 0
        self.current_steps = 0
    
    def get_state(self, food_positions: List[Tuple[int, int]], other_snakes: List['MultiSpeciesSnake']) -> List[float]:
        """Obtiene el estado para la IA incluyendo otras serpientes"""
        if not self.is_alive:
            return [0.0] * 30  # Estado neutro si está muerta
        
        head_x, head_y = self.snake[0]
        state = []
        
        # 1. Peligros en 8 direcciones (paredes, propio cuerpo, otras serpientes)
        directions_8 = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
        
        for dx, dy in directions_8:
            new_x, new_y = head_x + dx, head_y + dy
            danger = 0.0
            
            # Peligro de pared
            if new_x < 0 or new_x >= self.config.GRID_WIDTH or new_y < 0 or new_y >= self.config.GRID_HEIGHT:
                danger = 1.0
            # Peligro de propio cuerpo
            elif (new_x, new_y) in self.snake:
                danger = 0.8
            else:
                # Peligro de otras serpientes
                for other_snake in other_snakes:
                    if other_snake != self and other_snake.is_alive:
                        if (new_x, new_y) in other_snake.snake:
                            danger = 0.6
                            break
            
            state.append(danger)
        
        # 2. Dirección actual (4 valores)
        current_dir = [0.0, 0.0, 0.0, 0.0]
        direction_map = {Direction.UP: 0, Direction.DOWN: 1, Direction.LEFT: 2, Direction.RIGHT: 3}
        current_dir[direction_map[self.direction]] = 1.0
        state.extend(current_dir)
        
        # 3. Comida más cercana (4 valores: dirección x, y, distancia, ángulo)
        if food_positions:
            closest_food = min(food_positions, key=lambda f: abs(f[0] - head_x) + abs(f[1] - head_y))
            food_dir_x = (closest_food[0] - head_x) / self.config.GRID_WIDTH
            food_dir_y = (closest_food[1] - head_y) / self.config.GRID_HEIGHT
            food_distance = math.sqrt((closest_food[0] - head_x)**2 + (closest_food[1] - head_y)**2) / math.sqrt(self.config.GRID_WIDTH**2 + self.config.GRID_HEIGHT**2)
            food_angle = math.atan2(closest_food[1] - head_y, closest_food[0] - head_x) / math.pi
            state.extend([food_dir_x, food_dir_y, food_distance, food_angle])
        else:
            state.extend([0.0, 0.0, 1.0, 0.0])
        
        # 4. Serpiente enemiga más cercana (4 valores)
        closest_enemy_distance = 1.0
        closest_enemy_dir_x = 0.0
        closest_enemy_dir_y = 0.0
        enemy_threat = 0.0
        
        for other_snake in other_snakes:
            if other_snake != self and other_snake.is_alive and other_snake.snake:
                other_head = other_snake.snake[0]
                distance = math.sqrt((other_head[0] - head_x)**2 + (other_head[1] - head_y)**2)
                normalized_distance = distance / math.sqrt(self.config.GRID_WIDTH**2 + self.config.GRID_HEIGHT**2)
                
                if normalized_distance < closest_enemy_distance:
                    closest_enemy_distance = normalized_distance
                    closest_enemy_dir_x = (other_head[0] - head_x) / self.config.GRID_WIDTH
                    closest_enemy_dir_y = (other_head[1] - head_y) / self.config.GRID_HEIGHT
                    # Threat level based on enemy size vs own size
                    enemy_threat = len(other_snake.snake) / (len(self.snake) + 1)
        
        state.extend([closest_enemy_dir_x, closest_enemy_dir_y, closest_enemy_distance, enemy_threat])
        
        # 5. Estado propio (6 valores)
        snake_length = len(self.snake) / (self.config.GRID_WIDTH * self.config.GRID_HEIGHT)
        wall_distances = [
            head_x / self.config.GRID_WIDTH,                        # izquierda
            (self.config.GRID_WIDTH - head_x - 1) / self.config.GRID_WIDTH,  # derecha
            head_y / self.config.GRID_HEIGHT,                       # arriba
            (self.config.GRID_HEIGHT - head_y - 1) / self.config.GRID_HEIGHT, # abajo
        ]
        energy = max(0, 1 - self.steps_without_food / self.config.MAX_STEPS_WITHOUT_FOOD)
        relative_size = len(self.snake) / max(1, max(len(s.snake) for s in other_snakes if s.is_alive) if other_snakes else 1)
        
        # Estadísticas adicionales para completar 30 características
        kills_normalized = self.kills / max(1, len(other_snakes))
        foods_normalized = self.foods_eaten / max(1, self.current_steps + 1)
        survival_time = self.current_steps / self.config.MAX_STEPS_WITHOUT_FOOD
        
        state.extend([snake_length, *wall_distances, energy, relative_size, kills_normalized, foods_normalized, survival_time])
        
        return state[:30]  # Asegurar exactamente 30 características
    
    def step(self, action: int, food_positions: List[Tuple[int, int]], other_snakes: List['MultiSpeciesSnake']) -> Tuple[float, bool]:
        """Ejecuta una acción"""
        if not self.is_alive:
            return -10.0, True
        
        # Cambiar dirección
        if action == 1:  # Girar izquierda
            self._turn_left()
        elif action == 2:  # Girar derecha
            self._turn_right()
        
        # Mover
        head_x, head_y = self.snake[0]
        dx, dy = self.direction.value
        new_head = (head_x + dx, head_y + dy)
        
        # Verificar colisiones
        reward = 0.0
        food_eaten = False
        
        # Colisión con paredes
        if (new_head[0] < 0 or new_head[0] >= self.config.GRID_WIDTH or
            new_head[1] < 0 or new_head[1] >= self.config.GRID_HEIGHT):
            self.is_alive = False
            return -100.0, True
        
        # Colisión con propio cuerpo
        if new_head in self.snake:
            self.is_alive = False
            return -100.0, True
        
        # Colisión con otras serpientes
        for other_snake in other_snakes:
            if other_snake != self and other_snake.is_alive:
                if new_head in other_snake.snake:
                    self.is_alive = False
                    # Si chocamos con la cabeza de otra serpiente, ambas mueren
                    if new_head == other_snake.snake[0]:
                        other_snake.is_alive = False
                        reward = -50.0  # Menos penalización por empate
                    else:
                        reward = -75.0  # Penalización por chocar con cuerpo
                        other_snake.kills += 1  # La otra serpiente obtiene un kill
                    return reward, True
        
        # Mover serpiente
        self.snake.insert(0, new_head)
        
        # Verificar si comió
        if new_head in food_positions:
            food_eaten = True
            self.foods_eaten += 1
            self.steps_without_food = 0
            reward += 200.0  # Gran recompensa por comer
            
            # Bonus por tamaño relativo
            avg_size = sum(len(s.snake) for s in other_snakes if s.is_alive) / max(1, len([s for s in other_snakes if s.is_alive]))
            if len(self.snake) > avg_size:
                reward += 50.0  # Bonus por ser más grande que el promedio
        else:
            # Remover cola si no comió
            self.snake.pop()
            self.steps_without_food += 1
            
            # Recompensa por supervivencia básica
            reward += 0.1
            
            # Recompensa por acercarse a comida
            if food_positions:
                closest_food = min(food_positions, key=lambda f: abs(f[0] - new_head[0]) + abs(f[1] - new_head[1]))
                old_distance = abs(head_x - closest_food[0]) + abs(head_y - closest_food[1])
                new_distance = abs(new_head[0] - closest_food[0]) + abs(new_head[1] - closest_food[1])
                if new_distance < old_distance:
                    reward += 2.0
                elif new_distance > old_distance:
                    reward -= 1.0
        
        self.current_steps += 1
        self.total_steps += 1
        
        # Muerte por inanición
        if self.steps_without_food > self.config.MAX_STEPS_WITHOUT_FOOD:
            self.is_alive = False
            return -50.0, True
        
        return reward, False
    
    def _turn_left(self):
        """Gira a la izquierda"""
        directions = [Direction.UP, Direction.LEFT, Direction.DOWN, Direction.RIGHT]
        current_index = directions.index(self.direction)
        self.direction = directions[(current_index + 1) % 4]
    
    def _turn_right(self):
        """Gira a la derecha"""
        directions = [Direction.UP, Direction.RIGHT, Direction.DOWN, Direction.LEFT]
        current_index = directions.index(self.direction)
        self.direction = directions[(current_index + 1) % 4]
    
    def get_fitness(self) -> float:
        """Calcula fitness considerando competencia"""
        fitness = 0.0
        
        # Fitness base por comida (muy importante)
        fitness += self.foods_eaten * 500.0
        
        # Fitness por supervivencia
        fitness += self.current_steps * 0.5
        
        # Fitness por kills (eliminar competencia)
        fitness += self.kills * 300.0
        
        # Fitness por tamaño final
        fitness += len(self.snake) * 100.0
        
        # Penalización por muerte temprana
        if not self.is_alive and self.current_steps < 50:
            fitness -= 200.0
        
        return max(0.0, fitness)

class MultiSpeciesGame:
    """Juego con múltiples especies compitiendo"""
    
    def __init__(self, config: MultiSpeciesGameConfig = None, headless: bool = False):
        self.config = config or MultiSpeciesGameConfig()
        self.headless = headless
        
        if not headless:
            pygame.init()
            self.screen = pygame.display.set_mode((self.config.WINDOW_WIDTH, self.config.WINDOW_HEIGHT))
            pygame.display.set_caption("Snake AI - Multi-Species Battle")
            self.clock = pygame.time.Clock()
            self.font = pygame.font.Font(None, 24)
        
        self.reset()
    
    def reset(self):
        """Reinicia el juego"""
        self.snakes = []  # Se llenará cuando se agreguen serpientes
        self.food_positions = []
        self.steps = 0
        self.generation_stats = {species.name: {"alive": 0, "foods": 0, "kills": 0} for species in self.config.SPECIES}
        self._place_foods()
    
    def add_snake(self, species_id: int, ai_genome=None) -> MultiSpeciesSnake:
        """Agrega una serpiente de una especie específica"""
        snake = MultiSpeciesSnake(species_id, self.config, ai_genome)
        self.snakes.append(snake)
        return snake
    
    def _place_foods(self):
        """Coloca múltiples comidas en el mapa"""
        self.food_positions = []
        occupied_positions = set()
        
        # Agregar posiciones ocupadas por serpientes
        for snake in self.snakes:
            if snake.is_alive:
                occupied_positions.update(snake.snake)
        
        attempts = 0
        while len(self.food_positions) < self.config.FOODS_COUNT and attempts < 100:
            food_pos = (random.randint(0, self.config.GRID_WIDTH - 1),
                       random.randint(0, self.config.GRID_HEIGHT - 1))
            if food_pos not in occupied_positions and food_pos not in self.food_positions:
                self.food_positions.append(food_pos)
            attempts += 1
    
    def step_all_snakes(self, actions: Dict[int, int]) -> bool:
        """Ejecuta un paso para todas las serpientes"""
        alive_snakes = [s for s in self.snakes if s.is_alive]
        
        if len(alive_snakes) <= 1:
            return True  # Juego terminado
        
        # Ejecutar acciones para cada serpiente viva
        foods_to_remove = []
        
        for i, snake in enumerate(self.snakes):
            if snake.is_alive and i in actions:
                reward, died = snake.step(actions[i], self.food_positions, self.snakes)
                
                # Verificar si comió alguna comida
                if snake.snake and snake.snake[0] in self.food_positions:
                    foods_to_remove.append(snake.snake[0])
        
        # Remover comidas comidas y agregar nuevas
        for food_pos in foods_to_remove:
            if food_pos in self.food_positions:
                self.food_positions.remove(food_pos)
        
        # Mantener siempre el número de comidas
        while len(self.food_positions) < self.config.FOODS_COUNT:
            self._place_foods()
        
        self.steps += 1
        
        # Actualizar estadísticas
        for species in self.config.SPECIES:
            species_id = self.config.SPECIES.index(species)
            species_snakes = [s for s in self.snakes if s.species_id == species_id and s.is_alive]
            self.generation_stats[species.name]["alive"] = len(species_snakes)
            self.generation_stats[species.name]["foods"] = sum(s.foods_eaten for s in self.snakes if s.species_id == species_id)
            self.generation_stats[species.name]["kills"] = sum(s.kills for s in self.snakes if s.species_id == species_id)
        
        # El juego continúa si hay más de una especie viva
        alive_species = set(s.species_id for s in self.snakes if s.is_alive)
        return len(alive_species) <= 1 or self.steps > 2000  # Límite de pasos
    
    def render(self):
        """Renderiza el juego"""
        if self.headless:
            return
        
        self.screen.fill(self.config.BLACK)
        
        # Dibujar comida
        for food_pos in self.food_positions:
            x, y = food_pos
            rect = pygame.Rect(x * self.config.GRID_SIZE, y * self.config.GRID_SIZE,
                             self.config.GRID_SIZE, self.config.GRID_SIZE)
            pygame.draw.rect(self.screen, self.config.RED, rect)
        
        # Dibujar serpientes
        for snake in self.snakes:
            if snake.is_alive and snake.snake:
                species_config = snake.species_config
                
                # Dibujar cuerpo
                for i, segment in enumerate(snake.snake):
                    x, y = segment
                    rect = pygame.Rect(x * self.config.GRID_SIZE, y * self.config.GRID_SIZE,
                                     self.config.GRID_SIZE, self.config.GRID_SIZE)
                    
                    # Cabeza en color más intenso
                    color = species_config.secondary_color if i == 0 else species_config.color
                    pygame.draw.rect(self.screen, color, rect)
                    
                    # Borde para mejor visibilidad
                    pygame.draw.rect(self.screen, self.config.WHITE, rect, 1)
        
        # Dibujar estadísticas
        self._draw_stats()
        
        pygame.display.flip()
        if hasattr(self, 'clock'):
            self.clock.tick(self.config.FPS)
    
    def _draw_stats(self):
        """Dibuja estadísticas de cada especie"""
        y_offset = 10
        
        for species in self.config.SPECIES:
            stats = self.generation_stats[species.name]
            text = f"{species.name}: Vivas:{stats['alive']} Comidas:{stats['foods']} Kills:{stats['kills']}"
            text_surface = self.font.render(text, True, species.secondary_color)
            self.screen.blit(text_surface, (10, y_offset))
            y_offset += 25
        
        # Información general
        alive_total = sum(1 for s in self.snakes if s.is_alive)
        steps_text = f"Paso: {self.steps} | Serpientes vivas: {alive_total}"
        steps_surface = self.font.render(steps_text, True, self.config.WHITE)
        self.screen.blit(steps_surface, (10, y_offset + 10))
    
    def get_species_fitness_stats(self) -> Dict[str, List[float]]:
        """Obtiene estadísticas de fitness por especie"""
        stats = {}
        
        for species_id, species in enumerate(self.config.SPECIES):
            species_snakes = [s for s in self.snakes if s.species_id == species_id]
            species_fitness = [s.get_fitness() for s in species_snakes]
            stats[species.name] = species_fitness
        
        return stats
    
    def close(self):
        """Cierra el juego"""
        if not self.headless:
            pygame.quit()