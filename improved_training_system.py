"""
Versión mejorada del sistema de recompensas y fitness para Snake AI
================================================================

Mejoras implementadas:
1. Sistema de recompensas más granular y significativo
2. Mejor incentivo para encontrar comida
3. Red neuronal con más información contextual
4. Algoritmo genético con mejor exploración
"""

import math
from typing import List, Tuple
from enum import Enum

class RewardType(Enum):
    """Tipos de recompensas en el juego"""
    FOOD_EATEN = "food_eaten"
    MOVE_TOWARDS_FOOD = "move_towards_food"
    MOVE_AWAY_FROM_FOOD = "move_away_from_food"
    SURVIVAL = "survival"
    DEATH = "death"
    LONG_SURVIVAL = "long_survival"
    EFFICIENT_PATH = "efficient_path"

class ImprovedRewardSystem:
    """Sistema de recompensas mejorado para entrenar mejor la IA"""
    
    def __init__(self):
        # Configuración de recompensas (ajustada para evitar círculos)
        self.rewards = {
            RewardType.FOOD_EATEN: 200.0,           # ENORME recompensa por comer
            RewardType.MOVE_TOWARDS_FOOD: 2.0,      # Mayor recompensa por acercarse
            RewardType.MOVE_AWAY_FROM_FOOD: -1.0,   # Mayor penalización por alejarse
            RewardType.SURVIVAL: 0.05,              # Menor recompensa por supervivencia
            RewardType.DEATH: -30.0,                # Menor penalización por muerte (para fomentar riesgo)
            RewardType.LONG_SURVIVAL: 1.0,          # Menor bonus por supervivencia larga
            RewardType.EFFICIENT_PATH: 0.3          # Bonus por movimientos eficientes
        }
        
        # Métricas para calcular recompensas
        self.previous_distance_to_food = None
        self.survival_bonus_threshold = 100  # Pasos para bonus de supervivencia (menos frecuente)
        self.steps_since_last_food = 0
        self.total_distance_traveled = 0.0
        self.previous_position = None
        
        # Anti-círculos: seguimiento de posiciones visitadas
        self.position_history = []
        self.position_frequency = {}
        self.last_progress_step = 0
        self.stagnation_penalty_threshold = 100
    
    def calculate_reward(self, game_state: dict, action_taken: int) -> float:
        """
        Calcula la recompensa basada en el estado del juego y la acción tomada
        
        Args:
            game_state: Diccionario con información del juego
            action_taken: Acción que tomó la IA (0, 1, 2)
        
        Returns:
            float: Recompensa total para esta acción
        """
        reward = 0.0
        
        # Extraer información del estado (manejo robusto de diferentes estructuras)
        is_alive = game_state['is_alive']
        food_eaten = game_state['food_eaten']
        steps = game_state['steps']
        snake_length = game_state['snake_length']
        
        # Extraer posiciones (manejo de diferentes formatos)
        if 'head_position' in game_state:
            # Snake_game.py format
            head_pos = game_state['head_position']
            food_pos = game_state['food_position']
        elif 'state' in game_state:
            # Evolutionary_frame.py format
            state = game_state['state']
            head_pos = (state[0], state[1])
            food_pos = (state[2], state[3])
        else:
            raise ValueError("game_state debe contener 'head_position' y 'food_position' o 'state'")
        
        # Calcular distancia actual a la comida
        current_distance = self._calculate_distance(head_pos, food_pos)
        
        # 1. Recompensa por comer comida
        if food_eaten:
            reward += self.rewards[RewardType.FOOD_EATEN]
            # Bonus adicional basado en eficiencia
            efficiency_bonus = 0
            if self.steps_since_last_food > 0:
                efficiency_bonus = max(0, 50 - self.steps_since_last_food) * 0.5
                reward += efficiency_bonus
            self.steps_since_last_food = 0
            print(f"🍎 Comida comida! Recompensa: {self.rewards[RewardType.FOOD_EATEN] + efficiency_bonus:.1f}")
        else:
            self.steps_since_last_food += 1
        
        # 2. Recompensa/penalización por movimiento hacia/desde comida
        if self.previous_distance_to_food is not None:
            if current_distance < self.previous_distance_to_food:
                # Se acercó a la comida - GRAN recompensa
                proximity_reward = self.rewards[RewardType.MOVE_TOWARDS_FOOD] * 3.0
                # Bonus adicional si está muy cerca
                if current_distance < 3.0:
                    proximity_reward *= 3.0
                reward += proximity_reward
                self.last_progress_step = steps  # Marcar progreso
                print(f"🎯 Progreso hacia comida: +{proximity_reward:.1f}")
            elif current_distance > self.previous_distance_to_food:
                # Se alejó de la comida - PENALIZACIÓN
                distance_penalty = self.rewards[RewardType.MOVE_AWAY_FROM_FOOD] * 2.0
                # Penalización adicional si se aleja mucho
                if current_distance > self.previous_distance_to_food + 2.0:
                    distance_penalty -= 1.0
                reward += distance_penalty
        
        # 3. Recompensa básica por supervivencia
        if is_alive:
            reward += self.rewards[RewardType.SURVIVAL]
            
            # Bonus por supervivencia larga
            if steps > 0 and steps % self.survival_bonus_threshold == 0:
                survival_bonus = self.rewards[RewardType.LONG_SURVIVAL] * (snake_length ** 0.5)
                reward += survival_bonus
                print(f"💪 Bonus supervivencia: {survival_bonus:.1f} (Paso {steps})")
        
        # 4. Penalización por muerte
        if not is_alive:
            death_penalty = self.rewards[RewardType.DEATH]
            # Penalización adicional por muerte temprana
            if steps < 20:
                death_penalty *= 1.5
            reward += death_penalty
            print(f"💀 Muerte en paso {steps}. Penalización: {death_penalty:.1f}")
        
        # 5. Sistema anti-círculos y estancamiento
        self.position_history.append(head_pos)
        if len(self.position_history) > 20:  # Mantener solo últimas 20 posiciones
            self.position_history.pop(0)
        
        # Contar frecuencia de posiciones
        pos_key = f"{head_pos[0]},{head_pos[1]}"
        self.position_frequency[pos_key] = self.position_frequency.get(pos_key, 0) + 1
        
        # Penalizar por revisitar posiciones muy frecuentemente
        if self.position_frequency[pos_key] > 3:
            repetition_penalty = -2.0 * self.position_frequency[pos_key]
            reward += repetition_penalty
            print(f"🔄 Penalización por repetición: {repetition_penalty:.1f}")
        
        # Penalizar estancamiento (sin progreso por mucho tiempo)
        if steps - self.last_progress_step > self.stagnation_penalty_threshold:
            stagnation_penalty = -10.0
            reward += stagnation_penalty
            print(f"⏰ Penalización por estancamiento: {stagnation_penalty:.1f}")
        
        # 6. Bonus por movimiento eficiente (no quedarse quieto)
        if self.previous_position is not None and head_pos != self.previous_position:
            reward += self.rewards[RewardType.EFFICIENT_PATH]
            
            # Calcular distancia recorrida
            distance_moved = self._calculate_distance(head_pos, self.previous_position)
            self.total_distance_traveled += distance_moved
            
            # Bonus por exploración de nuevas áreas
            if self.position_frequency[pos_key] == 1:  # Primera vez en esta posición
                exploration_bonus = 0.5
                reward += exploration_bonus
        
        # Actualizar métricas para próxima iteración
        self.previous_distance_to_food = current_distance
        self.previous_position = head_pos
        
        return reward
    
    def calculate_final_fitness(self, game_stats: dict) -> float:
        """
        Calcula el fitness final al terminar el juego
        
        Args:
            game_stats: Estadísticas finales del juego
            
        Returns:
            float: Fitness total del juego
        """
        score = game_stats['score']
        steps = game_stats['steps']
        max_snake_length = game_stats['max_snake_length']
        total_reward = game_stats['total_reward']
        
        # Fitness base: recompensa total acumulada
        fitness = total_reward
        
        # Componentes adicionales del fitness
        # 1. Bonus exponencial por puntuación (comer comida es MUY importante)
        if score > 0:
            score_bonus = (score ** 1.5) * 50
            fitness += score_bonus
            print(f"🎯 Bonus puntuación: {score_bonus:.1f} (Score: {score})")
        
        # 2. Bonus por supervivencia (con diminishing returns)
        survival_bonus = min(steps * 0.2, 100)  # Máximo 100 puntos por supervivencia
        fitness += survival_bonus
        
        # 3. Bonus por crecimiento de serpiente
        growth_bonus = (max_snake_length - 1) * 25  # 25 puntos por cada segmento extra
        fitness += growth_bonus
        
        # 4. Penalización por ineficiencia extrema
        if steps > 300 and score == 0:
            fitness -= 50  # Penalizar por vagabundear sin propósito
        
        # 5. Bonus por eficiencia (score alto en pocos pasos)
        if score > 0 and steps > 0:
            efficiency_ratio = score / (steps / 100.0)  # Score por cada 100 pasos
            if efficiency_ratio > 1.0:
                efficiency_bonus = efficiency_ratio * 20
                fitness += efficiency_bonus
        
        return max(0, fitness)  # Asegurar que el fitness no sea negativo
    
    def _calculate_distance(self, pos1: Tuple[int, int], pos2: Tuple[int, int]) -> float:
        """Calcula la distancia euclidiana entre dos posiciones"""
        return math.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)
    
    def reset(self):
        """Reinicia las métricas para un nuevo juego"""
        self.previous_distance_to_food = None
        self.steps_since_last_food = 0
        self.total_distance_traveled = 0.0
        self.previous_position = None
        
        # Reiniciar anti-círculos
        self.position_history = []
        self.position_frequency = {}
        self.last_progress_step = 0
    
    def get_total_reward(self) -> float:
        """Retorna 0 como placeholder - el fitness se calcula en evolutionary_frame.py"""
        return 0.0

class ImprovedStateRepresentation:
    """Representación mejorada del estado del juego para la IA"""
    
    @staticmethod
    def get_enhanced_state(game) -> List[float]:
        """
        Obtiene una representación mejorada del estado del juego
        
        Returns:
            List[float]: Estado mejorado con 24 características
        """
        head_x, head_y = game.snake[0]
        food_x, food_y = game.food
        
        state = []
        
        # 1. Peligros en 8 direcciones (más información direccional)
        danger_directions = [
            (-1, -1), (0, -1), (1, -1),  # Arriba-izq, Arriba, Arriba-der
            (-1,  0),          (1,  0),  # Izquierda,        Derecha  
            (-1,  1), (0,  1), (1,  1)   # Abajo-izq, Abajo, Abajo-der
        ]
        
        for dx, dy in danger_directions:
            new_x, new_y = head_x + dx, head_y + dy
            danger = (new_x < 0 or new_x >= game.config.GRID_WIDTH or 
                     new_y < 0 or new_y >= game.config.GRID_HEIGHT or
                     (new_x, new_y) in game.snake)
            state.append(1.0 if danger else 0.0)
        
        # 2. Dirección actual (one-hot) - 4 valores
        current_dir = [0.0, 0.0, 0.0, 0.0]
        if game.direction.name == 'UP':
            current_dir[0] = 1.0
        elif game.direction.name == 'DOWN':
            current_dir[1] = 1.0
        elif game.direction.name == 'LEFT':
            current_dir[2] = 1.0
        elif game.direction.name == 'RIGHT':
            current_dir[3] = 1.0
        state.extend(current_dir)
        
        # 3. Información de la comida - 4 valores
        # Dirección hacia la comida (normalizada)
        food_dir_x = (food_x - head_x) / game.config.GRID_WIDTH
        food_dir_y = (food_y - head_y) / game.config.GRID_HEIGHT
        
        # Distancia a la comida (normalizada)
        max_distance = math.sqrt(game.config.GRID_WIDTH**2 + game.config.GRID_HEIGHT**2)
        food_distance = math.sqrt((food_x - head_x)**2 + (food_y - head_y)**2) / max_distance
        
        # Ángulo hacia la comida (normalizado a [-1, 1])
        angle_to_food = math.atan2(food_y - head_y, food_x - head_x) / math.pi
        
        state.extend([food_dir_x, food_dir_y, food_distance, angle_to_food])
        
        # 4. Información de la serpiente - 3 valores
        snake_length = len(game.snake) / (game.config.GRID_WIDTH * game.config.GRID_HEIGHT)
        
        # Distancia al centro del tablero (puede ayudar con estrategia)
        center_x, center_y = game.config.GRID_WIDTH // 2, game.config.GRID_HEIGHT // 2
        distance_to_center = math.sqrt((head_x - center_x)**2 + (head_y - center_y)**2) / max_distance
        
        # Espacio libre alrededor (promedio de celdas libres en un radio de 2)
        free_space = ImprovedStateRepresentation._calculate_free_space(game, head_x, head_y, radius=2)
        
        state.extend([snake_length, distance_to_center, free_space])
        
        # 5. Información temporal - 2 valores
        # Pasos sin comer (normalizado)
        steps_without_food = min(game.steps_without_food / game.config.MAX_STEPS_WITHOUT_FOOD, 1.0)
        
        # Progreso del juego (normalizado)
        game_progress = min(game.steps / 500.0, 1.0)  # Asumir máximo 500 pasos por juego
        
        state.extend([steps_without_food, game_progress])
        
        # 6. Información de paredes - 4 valores (distancias normalizadas)
        wall_distances = [
            head_x / game.config.GRID_WIDTH,                    # Distancia a pared izquierda
            (game.config.GRID_WIDTH - head_x - 1) / game.config.GRID_WIDTH,  # Distancia a pared derecha
            head_y / game.config.GRID_HEIGHT,                   # Distancia a pared superior
            (game.config.GRID_HEIGHT - head_y - 1) / game.config.GRID_HEIGHT # Distancia a pared inferior
        ]
        state.extend(wall_distances)
        
        return state  # Total: 8 + 4 + 4 + 3 + 2 + 4 = 25 características
    
    @staticmethod
    def _calculate_free_space(game, x: int, y: int, radius: int = 2) -> float:
        """Calcula el espacio libre alrededor de una posición"""
        free_cells = 0
        total_cells = 0
        
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                if dx == 0 and dy == 0:
                    continue
                    
                check_x, check_y = x + dx, y + dy
                total_cells += 1
                
                if (0 <= check_x < game.config.GRID_WIDTH and 
                    0 <= check_y < game.config.GRID_HEIGHT and
                    (check_x, check_y) not in game.snake):
                    free_cells += 1
        
        return free_cells / total_cells if total_cells > 0 else 0.0

def get_improved_training_config():
    """Retorna configuración de entrenamiento mejorada"""
    return {
        'population_size': 80,  # Aumentar diversidad
        'mutation_rate': 0.15,  # Aumentar exploración
        'mutation_strength': 0.4,  # Mutaciones más grandes
        'crossover_rate': 0.7,
        'species_threshold': 2.0,  # Permitir más especies
        'max_stagnation': 20,  # Más paciencia con especies
        'games_per_genome': 3,  # Más evaluaciones por genoma
        'max_game_steps': 500,  # Permitir juegos más largos
        'elitism_percentage': 0.1  # Mantener mejores 10%
    }

def get_improved_neural_network_config():
    """Retorna configuración mejorada de red neuronal"""
    return {
        'input_size': 25,  # Estados mejorados
        'hidden_sizes': [32, 24, 16],  # Red más profunda
        'output_size': 3,
        'activation_function': 'tanh'  # Mejor para este problema
    }