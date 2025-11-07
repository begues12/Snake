import numpy as np
import math
from typing import List, Tuple
from genetic_algorithm import Genome

class NeuralNetwork:
    """Red neuronal feedforward para controlar la serpiente"""
    
    def __init__(self, input_size: int = 15, hidden_sizes: List[int] = None, output_size: int = 3):
        """
        Inicializa la red neuronal
        input_size: Número de neuronas de entrada (estado del juego)
        hidden_sizes: Lista con el tamaño de cada capa oculta
        output_size: Número de neuronas de salida (acciones: 0=recto, 1=izquierda, 2=derecha)
        """
        if hidden_sizes is None:
            hidden_sizes = [20, 12]  # Reducido para Raspberry Pi
        
        self.input_size = input_size
        self.hidden_sizes = hidden_sizes
        self.output_size = output_size
        
        # Construir arquitectura de la red
        self.layer_sizes = [input_size] + hidden_sizes + [output_size]
        self.weights = []
        self.biases = []
        
        # Calcular el número total de parámetros
        self.total_params = 0
        for i in range(len(self.layer_sizes) - 1):
            weight_count = self.layer_sizes[i] * self.layer_sizes[i + 1]
            bias_count = self.layer_sizes[i + 1]
            self.total_params += weight_count + bias_count
        
        # Inicializar pesos y sesgos
        self._initialize_random()
    
    def _initialize_random(self):
        """Inicializa pesos y sesgos aleatoriamente"""
        self.weights = []
        self.biases = []
        
        for i in range(len(self.layer_sizes) - 1):
            input_dim = self.layer_sizes[i]
            output_dim = self.layer_sizes[i + 1]
            
            # Inicialización Xavier/Glorot
            limit = math.sqrt(6.0 / (input_dim + output_dim))
            weight_matrix = np.random.uniform(-limit, limit, (input_dim, output_dim))
            bias_vector = np.zeros(output_dim)
            
            self.weights.append(weight_matrix)
            self.biases.append(bias_vector)
    
    def set_weights_from_genome(self, genome: Genome):
        """Configura los pesos de la red desde un genoma"""
        if len(genome.genes) != self.total_params:
            raise ValueError(f"El genoma debe tener {self.total_params} genes, pero tiene {len(genome.genes)}")
        
        gene_index = 0
        self.weights = []
        self.biases = []
        
        for i in range(len(self.layer_sizes) - 1):
            input_dim = self.layer_sizes[i]
            output_dim = self.layer_sizes[i + 1]
            
            # Extraer pesos
            weight_count = input_dim * output_dim
            weight_genes = genome.genes[gene_index:gene_index + weight_count]
            weight_matrix = np.array(weight_genes).reshape(input_dim, output_dim)
            self.weights.append(weight_matrix)
            gene_index += weight_count
            
            # Extraer sesgos
            bias_genes = genome.genes[gene_index:gene_index + output_dim]
            bias_vector = np.array(bias_genes)
            self.biases.append(bias_vector)
            gene_index += output_dim
    
    def _activation_function(self, x: np.ndarray, function: str = 'relu') -> np.ndarray:
        """Aplica función de activación"""
        if function == 'relu':
            return np.maximum(0, x)
        elif function == 'tanh':
            return np.tanh(x)
        elif function == 'sigmoid':
            return 1 / (1 + np.exp(-np.clip(x, -500, 500)))  # Clip para evitar overflow
        elif function == 'softmax':
            exp_x = np.exp(x - np.max(x))  # Estabilidad numérica
            return exp_x / np.sum(exp_x)
        else:
            return x  # Linear
    
    def forward(self, inputs: List[float]) -> List[float]:
        """Propagación hacia adelante"""
        if len(inputs) != self.input_size:
            raise ValueError(f"Se esperaban {self.input_size} entradas, pero se recibieron {len(inputs)}")
        
        # Convertir entrada a numpy array
        activations = np.array(inputs, dtype=np.float32)
        
        # Procesar cada capa
        for i, (weight_matrix, bias_vector) in enumerate(zip(self.weights, self.biases)):
            # Multiplicación matricial + sesgo
            z = np.dot(activations, weight_matrix) + bias_vector
            
            # Aplicar función de activación
            if i < len(self.weights) - 1:  # Capas ocultas
                activations = self._activation_function(z, 'tanh')
            else:  # Capa de salida
                activations = self._activation_function(z, 'softmax')
        
        return activations.tolist()
    
    def predict_action(self, game_state: List[float]) -> int:
        """Predice la mejor acción dada el estado del juego"""
        outputs = self.forward(game_state)
        return int(np.argmax(outputs))
    
    def predict_action_with_exploration(self, game_state: List[float], epsilon: float = 0.0) -> int:
        """Predice acción con exploración epsilon-greedy"""
        if np.random.random() < epsilon:
            return np.random.randint(0, self.output_size)
        else:
            return self.predict_action(game_state)

class SnakeAI:
    """Controlador de IA para el juego Snake usando red neuronal"""
    
    def __init__(self, input_size: int = 15, hidden_sizes: List[int] = None, output_size: int = 3):
        """
        Inicializa la IA del Snake
        
        Estado de entrada (15 características):
        - 4 valores de peligro en direcciones principales (arriba, abajo, izquierda, derecha)
        - 4 valores de dirección actual (one-hot)
        - 2 valores de dirección hacia la comida (x, y normalizado)
        - 1 valor de distancia a la comida (normalizado)
        - 1 valor de longitud de la serpiente (normalizado)
        - 3 valores de distancia a paredes (izquierda, derecha, arriba)
        
        Salida (3 acciones):
        - 0: Mantener dirección
        - 1: Girar a la izquierda
        - 2: Girar a la derecha
        """
        if hidden_sizes is None:
            hidden_sizes = [20, 12]  # Arquitectura optimizada para Raspberry Pi
        
        self.neural_network = NeuralNetwork(input_size, hidden_sizes, output_size)
        self.genome = None
    
    def load_genome(self, genome: Genome):
        """Carga un genoma en la red neuronal"""
        self.genome = genome
        self.neural_network.set_weights_from_genome(genome)
    
    def get_action(self, game_state: List[float], exploration_rate: float = 0.0) -> int:
        """Obtiene la acción a tomar dado el estado del juego"""
        if self.genome is None:
            # Si no hay genoma cargado, acción aleatoria
            return np.random.randint(0, 3)
        
        return self.neural_network.predict_action_with_exploration(game_state, exploration_rate)
    
    def get_parameter_count(self) -> int:
        """Retorna el número total de parámetros de la red"""
        return self.neural_network.total_params
    
    def get_network_info(self) -> dict:
        """Retorna información sobre la arquitectura de la red"""
        return {
            'input_size': self.neural_network.input_size,
            'hidden_sizes': self.neural_network.hidden_sizes,
            'output_size': self.neural_network.output_size,
            'total_parameters': self.neural_network.total_params,
            'layer_sizes': self.neural_network.layer_sizes
        }

def create_optimized_ai_for_raspberry_pi() -> SnakeAI:
    """Crea una IA optimizada para Raspberry Pi con menos parámetros"""
    try:
        from improved_training_system import get_improved_neural_network_config
        config = get_improved_neural_network_config()
        print(f"🧠 Usando configuración mejorada: {config['input_size']} -> {config['hidden_sizes']} -> {config['output_size']}")
        return SnakeAI(
            input_size=config['input_size'],
            hidden_sizes=config['hidden_sizes'],
            output_size=config['output_size']
        )
    except ImportError:
        print("⚠️  Usando configuración básica de red neuronal")
        # Arquitectura más pequeña para mejor rendimiento (fallback)
        return SnakeAI(input_size=15, hidden_sizes=[16, 8], output_size=3)

def create_multi_species_ai() -> SnakeAI:
    """Crea una IA optimizada para multi-especies con detección de enemigos"""
    print("🧠 Usando configuración multi-especie: 30 -> [32, 24, 16] -> 3")
    return SnakeAI(
        input_size=30,        # Estados con información de enemigos
        hidden_sizes=[32, 24, 16],  # Red profunda para decisiones complejas
        output_size=3         # Arriba, Abajo, Izquierda, Derecha
    )