import pygame
import random
import math
from enum import Enum
from typing import List, Tuple, Optional

class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

class SnakeGameConfig:
    """Configuración optimizada para Raspberry Pi"""
    WINDOW_WIDTH = 400  # Reducido para mejor rendimiento
    WINDOW_HEIGHT = 400
    GRID_SIZE = 20
    GRID_WIDTH = WINDOW_WIDTH // GRID_SIZE
    GRID_HEIGHT = WINDOW_HEIGHT // GRID_SIZE
    
    # Colores
    BLACK = (0, 0, 0)
    GREEN = (0, 255, 0)
    RED = (255, 0, 0)
    WHITE = (255, 255, 255)
    
    # Configuración de juego
    FPS = 15  # Reducido para Raspberry Pi
    MAX_STEPS_WITHOUT_FOOD = 200

class SnakeGame:
    def __init__(self, config: SnakeGameConfig = None, headless: bool = False):
        self.config = config or SnakeGameConfig()
        self.headless = headless
        
        if not headless:
            pygame.init()
            self.screen = pygame.display.set_mode((self.config.WINDOW_WIDTH, self.config.WINDOW_HEIGHT))
            pygame.display.set_caption("AI Snake - Genetic Algorithm")
            self.clock = pygame.time.Clock()
        
        # Sistema de recompensas mejorado
        try:
            from improved_training_system import ImprovedRewardSystem
            self.reward_system = ImprovedRewardSystem()
            self.use_improved_rewards = True
        except ImportError:
            self.reward_system = None
            self.use_improved_rewards = False
        
        self.total_reward = 0.0
        self.max_snake_length = 1
        
        self.reset()
    
    def reset(self):
        """Reinicia el juego"""
        self.snake = [(self.config.GRID_WIDTH // 2, self.config.GRID_HEIGHT // 2)]
        self.direction = Direction.RIGHT
        self.food = self._place_food()
        self.score = 0
        self.steps = 0
        self.steps_without_food = 0
        self.is_alive = True
        self.total_reward = 0.0
        self.max_snake_length = 1
        
        # Reiniciar sistema de recompensas
        if self.reward_system:
            self.reward_system.reset()
        
    def _place_food(self) -> Tuple[int, int]:
        """Coloca comida en una posición aleatoria"""
        while True:
            food_pos = (random.randint(0, self.config.GRID_WIDTH - 1),
                       random.randint(0, self.config.GRID_HEIGHT - 1))
            if food_pos not in self.snake:
                return food_pos
    
    def get_state(self) -> List[float]:
        """Obtiene el estado actual del juego para la IA"""
        # Usar el sistema mejorado de representación de estado
        try:
            from improved_training_system import ImprovedStateRepresentation
            return ImprovedStateRepresentation.get_enhanced_state(self)
        except ImportError:
            # Fallback al sistema original si no está disponible
            return self._get_basic_state()
    
    def _get_basic_state(self) -> List[float]:
        """Sistema básico de estado (fallback)"""
        head_x, head_y = self.snake[0]
        food_x, food_y = self.food
        
        # Peligros en las 4 direcciones principales (arriba, abajo, izquierda, derecha)
        dangers = []
        directions = [(0, -1), (0, 1), (-1, 0), (1, 0)]  # UP, DOWN, LEFT, RIGHT
        
        for dx, dy in directions:
            new_x, new_y = head_x + dx, head_y + dy
            # Revisar colisión con paredes o con el cuerpo
            danger = (new_x < 0 or new_x >= self.config.GRID_WIDTH or 
                     new_y < 0 or new_y >= self.config.GRID_HEIGHT or
                     (new_x, new_y) in self.snake)
            dangers.append(1.0 if danger else 0.0)
        
        # Dirección actual (one-hot encoding)
        current_dir = [0.0, 0.0, 0.0, 0.0]
        if self.direction == Direction.UP:
            current_dir[0] = 1.0
        elif self.direction == Direction.DOWN:
            current_dir[1] = 1.0
        elif self.direction == Direction.LEFT:
            current_dir[2] = 1.0
        elif self.direction == Direction.RIGHT:
            current_dir[3] = 1.0
        
        # Dirección hacia la comida (normalizada)
        food_dir_x = (food_x - head_x) / self.config.GRID_WIDTH
        food_dir_y = (food_y - head_y) / self.config.GRID_HEIGHT
        
        # Distancia a la comida (normalizada)
        food_distance = math.sqrt((food_x - head_x)**2 + (food_y - head_y)**2) / math.sqrt(self.config.GRID_WIDTH**2 + self.config.GRID_HEIGHT**2)
        
        # Longitud de la serpiente (normalizada)
        snake_length = len(self.snake) / (self.config.GRID_WIDTH * self.config.GRID_HEIGHT)
        
        # Distancias a las paredes (normalizada)
        wall_left = head_x / self.config.GRID_WIDTH
        wall_right = (self.config.GRID_WIDTH - head_x - 1) / self.config.GRID_WIDTH
        wall_top = head_y / self.config.GRID_HEIGHT
        
        state = dangers + current_dir + [food_dir_x, food_dir_y, food_distance, snake_length, wall_left, wall_right, wall_top]
        return state
    
    def step(self, action: int) -> Tuple[float, bool]:
        """
        Ejecuta una acción en el juego
        action: 0=mantener dirección, 1=girar izquierda, 2=girar derecha
        Retorna: (reward, game_over)
        """
        if not self.is_alive:
            return -10, True
        
        # Cambiar dirección basado en la acción
        if action == 1:  # Girar izquierda
            self._turn_left()
        elif action == 2:  # Girar derecha
            self._turn_right()
        # action == 0 mantiene la dirección actual
        
        # Mover la serpiente
        head_x, head_y = self.snake[0]
        dx, dy = self.direction.value
        new_head = (head_x + dx, head_y + dy)
        
        # Revisar colisiones
        if (new_head[0] < 0 or new_head[0] >= self.config.GRID_WIDTH or
            new_head[1] < 0 or new_head[1] >= self.config.GRID_HEIGHT or
            new_head in self.snake):
            self.is_alive = False
            
            # Usar sistema de recompensas mejorado si está disponible
            if self.use_improved_rewards:
                game_state = self._get_game_state_dict(food_eaten=False)
                reward = self.reward_system.calculate_reward(game_state, action)
                self.total_reward += reward
                return reward, True
            else:
                return -10, True
        
        # Agregar nueva cabeza
        self.snake.insert(0, new_head)
        
        # Calcular recompensa
        food_eaten = new_head == self.food
        
        # Revisar si comió
        if food_eaten:
            self.score += 1
            self.food = self._place_food()
            self.steps_without_food = 0
            # Actualizar longitud máxima
            self.max_snake_length = max(self.max_snake_length, len(self.snake))
        else:
            # Remover cola si no comió
            self.snake.pop()
            self.steps_without_food += 1
        
        self.steps += 1
        
        # Usar sistema de recompensas mejorado
        if self.use_improved_rewards:
            game_state = self._get_game_state_dict(food_eaten=food_eaten)
            reward = self.reward_system.calculate_reward(game_state, action)
            self.total_reward += reward
        else:
            # Sistema de recompensas básico
            if food_eaten:
                reward = 10
            else:
                # Pequeña recompensa por acercarse a la comida
                old_distance = math.sqrt((head_x - self.food[0])**2 + (head_y - self.food[1])**2)
                new_distance = math.sqrt((new_head[0] - self.food[0])**2 + (new_head[1] - self.food[1])**2)
                reward = 0.1 if new_distance < old_distance else -0.1
            self.total_reward += reward
        
        # Penalización por tomar demasiado tiempo sin comer
        if self.steps_without_food > self.config.MAX_STEPS_WITHOUT_FOOD:
            self.is_alive = False
            if self.use_improved_rewards:
                # El sistema mejorado ya maneja la penalización por muerte
                pass
            else:
                self.total_reward -= 5
            return reward, True
        
        return reward, False
    
    def _get_game_state_dict(self, food_eaten: bool = False) -> dict:
        """Crea diccionario de estado para el sistema de recompensas"""
        return {
            'head_position': self.snake[0],
            'food_position': self.food,
            'is_alive': self.is_alive,
            'food_eaten': food_eaten,
            'steps': self.steps,
            'snake_length': len(self.snake),
            'score': self.score
        }
    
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
    
    def render(self):
        """Dibuja el juego (solo si no es headless)"""
        if self.headless:
            return
        
        self.screen.fill(self.config.BLACK)
        
        # Dibujar serpiente
        for segment in self.snake:
            x, y = segment
            rect = pygame.Rect(x * self.config.GRID_SIZE, y * self.config.GRID_SIZE, 
                             self.config.GRID_SIZE, self.config.GRID_SIZE)
            pygame.draw.rect(self.screen, self.config.GREEN, rect)
        
        # Dibujar comida
        food_x, food_y = self.food
        food_rect = pygame.Rect(food_x * self.config.GRID_SIZE, food_y * self.config.GRID_SIZE,
                               self.config.GRID_SIZE, self.config.GRID_SIZE)
        pygame.draw.rect(self.screen, self.config.RED, food_rect)
        
        pygame.display.flip()
        if hasattr(self, 'clock'):
            self.clock.tick(self.config.FPS)
    
    def get_fitness(self) -> float:
        """Calcula el fitness para el algoritmo genético"""
        if self.use_improved_rewards:
            # Usar sistema de fitness mejorado
            game_stats = {
                'score': self.score,
                'steps': self.steps,
                'max_snake_length': self.max_snake_length,
                'total_reward': self.total_reward
            }
            return self.reward_system.calculate_final_fitness(game_stats)
        else:
            # Sistema básico de fitness
            return self.score * 100 + self.steps * 0.1
    
    def close(self):
        """Cierra el juego"""
        if not self.headless:
            pygame.quit()