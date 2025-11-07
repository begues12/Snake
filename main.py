#!/usr/bin/env python3
"""
Snake AI con Algoritmos Genéticos
================================

Un programa que entrena una IA para jugar Snake usando algoritmos genéticos
y redes neuronales. Optimizado para funcionar en Raspberry Pi.

Autor: GitHub Copilot
Fecha: Noviembre 2024
"""

import argparse
import sys
import os
import json
import time
from typing import Optional

# Agregar el directorio actual al path para importaciones
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from snake_game import SnakeGame, SnakeGameConfig
from neural_network import SnakeAI, create_optimized_ai_for_raspberry_pi
from genetic_algorithm import Genome
from trainer import EvolutionTrainer, TrainingConfig, load_best_genome
from raspberry_pi_config import (
    HardwareConfig, 
    get_raspberry_pi_optimized_config, 
    apply_config_to_classes,
    auto_configure,
    monitor_system_resources
)

def train_mode(args):
    """Modo de entrenamiento"""
    print("=== MODO ENTRENAMIENTO ===")
    
    # Modo visual especial
    if args.visual:
        print("Iniciando entrenamiento visual...")
        from visual_trainer import VisualTrainer
        
        config = TrainingConfig()
        config.population_size = 40  # Reducido para mejor visualización
        config.max_generations = 500
        config.games_per_genome = 2
        config.use_multiprocessing = False  # Necesario para visualización
        
        if args.population:
            config.population_size = args.population
        if args.generations:
            config.max_generations = args.generations
        
        trainer = VisualTrainer(config)
        trainer.run_visual_training()
        return
    
    # Modo entrenamiento mejorado
    if args.enhanced:
        print("Iniciando entrenamiento con consola mejorada...")
        from enhanced_trainer import EnhancedConsoleTrainer
        
        config = TrainingConfig()
        
        # Aplicar configuraciones específicas
        if args.raspberry_pi:
            rpi_config = get_raspberry_pi_optimized_config()
            config = apply_config_to_classes(rpi_config)
        elif args.auto_config:
            config = auto_configure()
        
        # Aplicar parámetros de línea de comandos
        if args.population:
            config.population_size = args.population
        if args.generations:
            config.max_generations = args.generations
        if args.workers is not None:
            config.max_workers = args.workers
            config.use_multiprocessing = args.workers > 1
        
        trainer = EnhancedConsoleTrainer(config)
        trainer.train()
        return
    
    if args.auto_config:
        print("Configuración automática basada en hardware...")
        config = auto_configure()
    else:
        # Configuración manual
        config = TrainingConfig()
        if args.raspberry_pi:
            print("Aplicando configuración optimizada para Raspberry Pi...")
            rpi_config = get_raspberry_pi_optimized_config()
            config = apply_config_to_classes(rpi_config)
    
    # Aplicar parámetros de línea de comandos
    if args.population:
        config.population_size = args.population
    if args.generations:
        config.max_generations = args.generations
    if args.workers is not None:
        config.max_workers = args.workers
        config.use_multiprocessing = args.workers > 1
    
    print(f"Configuración final:")
    print(f"  - Población: {config.population_size}")
    print(f"  - Generaciones máximas: {config.max_generations}")
    print(f"  - Workers: {config.max_workers}")
    print(f"  - Multiproceso: {config.use_multiprocessing}")
    
    # Crear entrenador y ejecutar
    trainer = EvolutionTrainer(config)
    
    # Configurar monitoreo de recursos si está disponible
    if args.monitor_resources:
        monitor = monitor_system_resources()
        print("Monitoreo de recursos activado")
        
        def print_resources():
            stats = monitor()
            print(f"CPU: {stats['cpu_percent']:.1f}% | "
                  f"RAM: {stats['memory_percent']:.1f}% | "
                  f"RAM libre: {stats['memory_available_mb']:.0f}MB", end="")
            if stats['temperature_c']:
                print(f" | Temp: {stats['temperature_c']:.1f}°C")
            else:
                print()
        
        # Mostrar recursos iniciales
        print_resources()
    
    try:
        trainer.train()
    except KeyboardInterrupt:
        print("\nEntrenamiento interrumpido por el usuario")
    except Exception as e:
        print(f"Error durante el entrenamiento: {e}")
        import traceback
        traceback.print_exc()

def play_mode(args):
    """Modo de juego con IA entrenada"""
    print("=== MODO JUEGO ===")
    
    # Cargar genoma
    if args.genome_file:
        if not os.path.exists(args.genome_file):
            print(f"Error: No se encuentra el archivo {args.genome_file}")
            return
        
        genome = load_best_genome(args.genome_file)
        if genome is None:
            print("Error cargando el genoma")
            return
    else:
        # Buscar el mejor genoma en el directorio de modelos guardados
        save_dir = "saved_models"
        if not os.path.exists(save_dir):
            print(f"No se encuentra el directorio {save_dir}")
            print("Ejecuta primero el entrenamiento o especifica un archivo de genoma con --genome-file")
            return
        
        # Buscar el archivo más reciente
        genome_files = [f for f in os.listdir(save_dir) if f.startswith("best_genome_") and f.endswith(".json")]
        if not genome_files:
            print("No se encontraron genomas entrenados")
            print("Ejecuta primero el entrenamiento")
            return
        
        # Obtener el más reciente por número de generación
        def extract_generation(filename):
            try:
                return int(filename.split("_gen_")[1].split(".")[0])
            except:
                return 0
        
        latest_file = max(genome_files, key=extract_generation)
        genome_path = os.path.join(save_dir, latest_file)
        
        print(f"Cargando genoma más reciente: {latest_file}")
        genome = load_best_genome(genome_path)
        if genome is None:
            print("Error cargando el genoma")
            return
    
    # Crear IA y cargar genoma
    ai = create_optimized_ai_for_raspberry_pi()
    ai.load_genome(genome)
    
    # Configurar juego
    if args.raspberry_pi or args.auto_config:
        config = get_raspberry_pi_optimized_config()
        apply_config_to_classes(config)
    
    # Crear y ejecutar juego
    game = SnakeGame(headless=False)
    
    print("Controles:")
    print("  - ESPACIO: Pausar/Reanudar")
    print("  - ESC: Salir")
    print("  - R: Reiniciar")
    
    import pygame
    
    running = True
    paused = False
    clock = pygame.time.Clock()
    
    games_played = 0
    total_score = 0
    
    while running:
        # Manejar eventos
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    paused = not paused
                    print("Pausado" if paused else "Reanudado")
                elif event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    print(f"Juego terminado. Puntuación: {game.score}, Pasos: {game.steps}")
                    total_score += game.score
                    games_played += 1
                    game.reset()
        
        if not paused and game.is_alive:
            # Obtener acción de la IA
            state = game.get_state()
            action = ai.get_action(state)
            
            # Ejecutar acción
            reward, game_over = game.step(action)
            
            if game_over:
                print(f"Juego terminado. Puntuación: {game.score}, Pasos: {game.steps}")
                total_score += game.score
                games_played += 1
                
                if args.auto_restart:
                    time.sleep(1)
                    game.reset()
                else:
                    print("Presiona R para reiniciar o ESC para salir")
        
        # Renderizar
        game.render()
        clock.tick(SnakeGameConfig.FPS)
    
    # Estadísticas finales
    if games_played > 0:
        avg_score = total_score / games_played
        print(f"\nEstadísticas finales:")
        print(f"  - Juegos jugados: {games_played}")
        print(f"  - Puntuación total: {total_score}")
        print(f"  - Puntuación promedio: {avg_score:.2f}")
    
    game.close()

def demo_mode(args):
    """Modo demostración rápida"""
    print("=== MODO DEMOSTRACIÓN ===")
    
    # Configuración para demo rápida
    config = TrainingConfig()
    config.population_size = 20
    config.max_generations = 10
    config.games_per_genome = 1
    config.max_steps_per_game = 200
    config.save_interval = 5
    config.show_best_every = 3
    config.use_multiprocessing = False  # Más simple para demo
    
    print("Ejecutando demostración rápida (10 generaciones, 20 individuos)")
    print("Esta es una demostración del funcionamiento, no un entrenamiento completo")
    
    trainer = EvolutionTrainer(config)
    
    try:
        trainer.train()
        print("\nDemostración completada")
    except KeyboardInterrupt:
        print("\nDemostración interrumpida")

def benchmark_mode(args):
    """Modo benchmark para probar rendimiento"""
    print("=== MODO BENCHMARK ===")
    
    hardware = HardwareConfig()
    monitor = monitor_system_resources()
    
    print("Ejecutando benchmark de rendimiento...")
    
    # Test 1: Crear población y evaluar
    print("\nTest 1: Evaluación de población")
    config = TrainingConfig()
    config.population_size = 50
    config.games_per_genome = 2
    config.max_steps_per_game = 300
    config.use_multiprocessing = args.workers != 1
    config.max_workers = args.workers or hardware.cpu_count
    
    trainer = EvolutionTrainer(config)
    
    start_time = time.time()
    fitness_scores = trainer.evaluate_population(trainer.genetic_algorithm.population)
    end_time = time.time()
    
    evaluation_time = end_time - start_time
    games_total = config.population_size * config.games_per_genome
    games_per_second = games_total / evaluation_time
    
    print(f"  - Tiempo de evaluación: {evaluation_time:.2f}s")
    print(f"  - Juegos totales: {games_total}")
    print(f"  - Juegos por segundo: {games_per_second:.2f}")
    
    # Test 2: Rendimiento de red neuronal
    print("\nTest 2: Rendimiento de red neuronal")
    ai = create_optimized_ai_for_raspberry_pi()
    dummy_state = [0.0] * 15
    
    start_time = time.time()
    for _ in range(10000):
        ai.get_action(dummy_state)
    end_time = time.time()
    
    nn_time = end_time - start_time
    predictions_per_second = 10000 / nn_time
    
    print(f"  - 10,000 predicciones: {nn_time:.2f}s")
    print(f"  - Predicciones por segundo: {predictions_per_second:.0f}")
    
    # Mostrar recursos del sistema
    print(f"\nRecursos del sistema:")
    stats = monitor()
    for key, value in stats.items():
        if value is not None:
            if 'percent' in key:
                print(f"  - {key}: {value:.1f}%")
            elif 'mb' in key:
                print(f"  - {key}: {value:.0f} MB")
            elif 'temperature' in key:
                print(f"  - {key}: {value:.1f}°C")
            else:
                print(f"  - {key}: {value}")
    
    # Recomendaciones
    print(f"\nRecomendaciones:")
    if games_per_second < 10:
        print("  - Considera reducir el tamaño de población")
        print("  - Reduce games_per_genome a 1")
        print("  - Reduce max_steps_per_game")
    
    if predictions_per_second < 1000:
        print("  - Considera usar una red neuronal más pequeña")
        print("  - Reduce el tamaño de las capas ocultas")
    
    if stats.get('memory_percent', 0) > 80:
        print("  - Reduce el tamaño de población")
        print("  - Desactiva gráficos (plot_stats=False)")
    
    if stats.get('temperature_c', 0) > 70:
        print("  - El sistema está caliente, considera reducir workers")
        print("  - Añade pausas entre generaciones")

def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description="Snake AI con Algoritmos Genéticos - Optimizado para Raspberry Pi",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  python main.py train                    # Entrenar con configuración automática
  python main.py train --enhanced         # Entrenar con consola mejorada y demos
  python main.py train --visual           # Entrenar con visualización en tiempo real
  python main.py train --raspberry-pi     # Entrenar optimizado para Raspberry Pi
  python main.py play                     # Jugar con la mejor IA entrenada
  python main.py demo                     # Demostración rápida
  python main.py benchmark                # Probar rendimiento del sistema
  python main.py frame                    # Cuadro evolutivo perpetuo (24/7)
  python main.py frame --raspberry-pi     # Cuadro optimizado para Raspberry Pi
        """
    )
    
    subparsers = parser.add_subparsers(dest='mode', help='Modo de operación')
    
    # Modo entrenamiento
    train_parser = subparsers.add_parser('train', help='Entrenar la IA')
    train_parser.add_argument('--population', type=int, help='Tamaño de población')
    train_parser.add_argument('--generations', type=int, help='Número máximo de generaciones')
    train_parser.add_argument('--workers', type=int, help='Número de workers para paralelización')
    train_parser.add_argument('--raspberry-pi', action='store_true', help='Usar configuración optimizada para Raspberry Pi')
    train_parser.add_argument('--auto-config', action='store_true', default=True, help='Configuración automática basada en hardware')
    train_parser.add_argument('--monitor-resources', action='store_true', help='Monitorear recursos del sistema')
    train_parser.add_argument('--visual', action='store_true', help='Entrenamiento con visualización en tiempo real')
    train_parser.add_argument('--enhanced', action='store_true', help='Entrenamiento con consola mejorada y demos periódicas')
    
    # Modo juego
    play_parser = subparsers.add_parser('play', help='Jugar con IA entrenada')
    play_parser.add_argument('--genome-file', type=str, help='Archivo de genoma específico a cargar')
    play_parser.add_argument('--auto-restart', action='store_true', help='Reiniciar automáticamente después de cada juego')
    play_parser.add_argument('--raspberry-pi', action='store_true', help='Usar configuración optimizada para Raspberry Pi')
    play_parser.add_argument('--auto-config', action='store_true', default=True, help='Configuración automática')
    
    # Modo demostración
    demo_parser = subparsers.add_parser('demo', help='Demostración rápida del sistema')
    
    # Modo benchmark
    benchmark_parser = subparsers.add_parser('benchmark', help='Probar rendimiento del sistema')
    
    # Modo cuadro evolutivo
    frame_parser = subparsers.add_parser('frame', help='Cuadro evolutivo perpetuo (24/7)')
    frame_parser.add_argument('--raspberry-pi', action='store_true', help='Optimizar para Raspberry Pi')
    frame_parser.add_argument('--fullscreen', action='store_true', help='Pantalla completa')
    frame_parser.add_argument('--auto-start', action='store_true', default=True, help='Auto-iniciar entrenamiento')
    benchmark_parser.add_argument('--workers', type=int, help='Número de workers para el test')
    
    args = parser.parse_args()
    
    if args.mode is None:
        parser.print_help()
        return
    
    # Ejecutar modo correspondiente
    try:
        if args.mode == 'train':
            train_mode(args)
        elif args.mode == 'play':
            play_mode(args)
        elif args.mode == 'demo':
            demo_mode(args)
        elif args.mode == 'benchmark':
            benchmark_mode(args)
        elif args.mode == 'frame':
            frame_mode(args)
    except Exception as e:
        print(f"Error ejecutando {args.mode}: {e}")
        import traceback
        traceback.print_exc()

def frame_mode(args):
    """Modo cuadro evolutivo perpetuo"""
    print("🖼️ Iniciando Cuadro Evolutivo Perpetuo...")
    
    try:
        from perpetual_frame import PerpetualEvolutionaryFrame
        
        # Crear cuadro evolutivo
        frame = PerpetualEvolutionaryFrame()
        
        # Aplicar configuraciones de argumentos
        if hasattr(args, 'raspberry_pi') and args.raspberry_pi:
            frame.config.adapt_for_raspberry_pi()
            print("🍓 Configuración adaptada para Raspberry Pi")
        
        if hasattr(args, 'fullscreen') and args.fullscreen:
            frame.config.display.fullscreen = True
            print("🖥️ Modo pantalla completa activado")
        
        if hasattr(args, 'auto_start') and args.auto_start:
            frame.auto_restart_training = True
            print("🚀 Auto-inicio de entrenamiento activado")
        
        # Ejecutar en modo perpetuo
        frame.run_perpetual()
        
    except ImportError as e:
        print(f"❌ Error importando cuadro evolutivo: {e}")
        print("   Asegúrate de que todos los archivos estén disponibles")
    except Exception as e:
        print(f"❌ Error ejecutando cuadro evolutivo: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()