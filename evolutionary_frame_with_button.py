"""
Configuración de Botón Físico para Raspberry Pi
==============================================

Este script configura un botón físico conectado a la Raspberry Pi
para controlar el cuadro evolutivo de Snake AI.

Conexiones recomendadas:
- Botón entre GPIO 18 y GND
- LED opcional en GPIO 24 (con resistencia 220Ω)
- Resistencia pull-up interna activada

Hardware requerido:
- Raspberry Pi (cualquier modelo con GPIO)
- Botón pulsador (momentáneo)
- Cables jumper
- LED y resistencia (opcional)
"""

import time
import threading
import pygame
import os
from datetime import datetime

# Intentar importar GPIO para Raspberry Pi
try:
    import RPi.GPIO as GPIO
    RASPBERRY_PI_AVAILABLE = True
    print("🍓 GPIO de Raspberry Pi detectado")
except ImportError:
    RASPBERRY_PI_AVAILABLE = False
    print("💻 Ejecutándose en modo PC (sin GPIO)")

class PhysicalButton:
    """Maneja el botón físico en Raspberry Pi"""
    
    def __init__(self, button_pin=18, led_pin=24):
        self.button_pin = button_pin
        self.led_pin = led_pin
        self.button_pressed = False
        self.last_press_time = 0
        self.debounce_time = 0.3  # 300ms debounce
        
        self.callbacks = {
            'on_press': None,
            'on_long_press': None,  # 3 segundos
            'on_double_press': None  # Doble click
        }
        
        self.press_count = 0
        self.press_start_time = 0
        self.long_press_triggered = False
        
        if RASPBERRY_PI_AVAILABLE:
            self.setup_gpio()
        else:
            print("⚠️  GPIO no disponible - usando controles de teclado")
    
    def setup_gpio(self):
        """Configura los pines GPIO"""
        try:
            GPIO.setwarnings(False)
            GPIO.setmode(GPIO.BCM)
            
            # Configurar botón con pull-up interno
            GPIO.setup(self.button_pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            
            # Configurar LED (opcional)
            if self.led_pin:
                GPIO.setup(self.led_pin, GPIO.OUT)
                GPIO.output(self.led_pin, GPIO.LOW)
            
            # Configurar interrupción para el botón
            GPIO.add_event_detect(
                self.button_pin, 
                GPIO.BOTH,  # Detectar presión y liberación
                callback=self._button_callback,
                bouncetime=50  # 50ms hardware debounce
            )
            
            print(f"✅ GPIO configurado - Botón: Pin {self.button_pin}, LED: Pin {self.led_pin}")
            
        except Exception as e:
            print(f"❌ Error configurando GPIO: {e}")
            global RASPBERRY_PI_AVAILABLE
            RASPBERRY_PI_AVAILABLE = False
    
    def _button_callback(self, channel):
        """Callback para interrupción del botón"""
        current_time = time.time()
        button_state = GPIO.input(self.button_pin)
        
        # Botón presionado (LOW debido a pull-up)
        if button_state == GPIO.LOW:
            if current_time - self.last_press_time > self.debounce_time:
                self.press_start_time = current_time
                self.press_count = 1
                self.long_press_triggered = False
                self.last_press_time = current_time
                
                # Iniciar timer para long press
                threading.Timer(3.0, self._check_long_press).start()
                
                print("🔘 Botón presionado")
        
        # Botón liberado (HIGH)
        else:
            if self.press_start_time > 0:
                press_duration = current_time - self.press_start_time
                
                if not self.long_press_triggered:
                    if press_duration < 0.5:  # Press corto
                        # Esperar posible segundo press para double click
                        threading.Timer(0.4, self._process_press).start()
                    
                self.press_start_time = 0
                print("🔘 Botón liberado")
    
    def _check_long_press(self):
        """Verifica si es un long press"""
        if (self.press_start_time > 0 and 
            time.time() - self.press_start_time >= 3.0 and
            GPIO.input(self.button_pin) == GPIO.LOW):
            
            self.long_press_triggered = True
            if self.callbacks['on_long_press']:
                self.callbacks['on_long_press']()
            print("🔘 Long press detectado")
    
    def _process_press(self):
        """Procesa el tipo de press después del delay"""
        if self.long_press_triggered:
            return
        
        current_time = time.time()
        
        # Verificar si hubo un segundo press (double click)
        if (current_time - self.last_press_time < 0.6 and 
            self.press_count > 1):
            
            if self.callbacks['on_double_press']:
                self.callbacks['on_double_press']()
            print("🔘 Double press detectado")
        
        else:
            # Press simple
            if self.callbacks['on_press']:
                self.callbacks['on_press']()
            print("🔘 Press simple detectado")
        
        self.press_count = 0
    
    def set_led(self, state):
        """Controla el LED indicador"""
        if RASPBERRY_PI_AVAILABLE and self.led_pin:
            try:
                GPIO.output(self.led_pin, GPIO.HIGH if state else GPIO.LOW)
            except:
                pass
    
    def blink_led(self, times=3, duration=0.2):
        """Hace parpadear el LED"""
        def blink():
            for _ in range(times):
                self.set_led(True)
                time.sleep(duration)
                self.set_led(False)
                time.sleep(duration)
        
        threading.Thread(target=blink, daemon=True).start()
    
    def cleanup(self):
        """Limpia la configuración GPIO"""
        if RASPBERRY_PI_AVAILABLE:
            try:
                GPIO.cleanup()
                print("🧹 GPIO limpiado")
            except:
                pass

class FrameController:
    """Controlador que integra el botón físico con el cuadro evolutivo"""
    
    def __init__(self, evolutionary_frame):
        self.frame = evolutionary_frame
        self.button = PhysicalButton()
        self.setup_button_callbacks()
        
        print("🎮 Controlador de botón configurado")
        print("   - Press simple: Iniciar/Pausar entrenamiento")
        print("   - Long press (3s): Reiniciar entrenamiento")
        print("   - Double press: Guardar estado")
    
    def setup_button_callbacks(self):
        """Configura las acciones del botón"""
        self.button.callbacks['on_press'] = self.handle_simple_press
        self.button.callbacks['on_long_press'] = self.handle_long_press
        self.button.callbacks['on_double_press'] = self.handle_double_press
    
    def handle_simple_press(self):
        """Maneja press simple - Iniciar/Pausar"""
        try:
            self.frame.handle_button_press()
            
            # Feedback visual con LED
            if self.frame.training_active:
                if self.frame.training_paused:
                    self.button.set_led(False)  # LED apagado = pausado
                else:
                    self.button.set_led(True)   # LED encendido = entrenando
            else:
                self.button.blink_led(2)  # Parpadeo = iniciando
            
        except Exception as e:
            print(f"❌ Error en simple press: {e}")
    
    def handle_long_press(self):
        """Maneja long press - Reiniciar"""
        try:
            self.frame.reset_training()
            self.button.blink_led(5, 0.1)  # Parpadeo rápido = reinicio
            self.button.set_led(False)
            
        except Exception as e:
            print(f"❌ Error en long press: {e}")
    
    def handle_double_press(self):
        """Maneja double press - Guardar"""
        try:
            self.frame.save_session()
            self.button.blink_led(3, 0.3)  # Parpadeo lento = guardado
            
        except Exception as e:
            print(f"❌ Error en double press: {e}")
    
    def update_led_status(self):
        """Actualiza el estado del LED según el estado del entrenamiento"""
        if not self.frame.training_active:
            self.button.set_led(False)
        elif self.frame.training_paused:
            # LED parpadeante para pausado
            self.button.set_led(int(time.time() * 2) % 2 == 0)
        else:
            self.button.set_led(True)
    
    def cleanup(self):
        """Limpia recursos"""
        self.button.cleanup()

def setup_raspberry_pi_optimizations():
    """Configura optimizaciones específicas para Raspberry Pi"""
    
    print("🍓 Configurando optimizaciones para Raspberry Pi...")
    
    # Configurar frecuencia de CPU (requiere permisos)
    try:
        import subprocess
        
        # Verificar temperatura
        temp_result = subprocess.run(['vcgencmd', 'measure_temp'], 
                                   capture_output=True, text=True)
        if temp_result.returncode == 0:
            temp_str = temp_result.stdout.strip()
            temp = float(temp_str.split('=')[1].split('\'')[0])
            print(f"🌡️  Temperatura CPU: {temp}°C")
            
            if temp > 70:
                print("⚠️  Temperatura alta - considera ventilación adicional")
    except:
        pass
    
    # Configurar memoria GPU (solo informativo)
    try:
        gpu_mem_result = subprocess.run(['vcgencmd', 'get_mem', 'gpu'], 
                                       capture_output=True, text=True)
        if gpu_mem_result.returncode == 0:
            gpu_mem = gpu_mem_result.stdout.strip()
            print(f"🎮 Memoria GPU: {gpu_mem}")
    except:
        pass
    
    # Configuraciones de Python para mejor rendimiento
    import gc
    gc.set_threshold(700, 10, 10)  # Menos agresivo el garbage collector
    
    print("✅ Optimizaciones aplicadas")

def create_systemd_service():
    """Crea un servicio systemd para inicio automático"""
    
    service_content = f"""[Unit]
Description=Snake AI Evolutionary Frame
After=graphical-session.target
Wants=graphical-session.target

[Service]
Type=simple
User=pi
Environment=DISPLAY=:0
WorkingDirectory={os.path.dirname(os.path.abspath(__file__))}
ExecStart=/usr/bin/python3 evolutionary_frame_with_button.py
Restart=always
RestartSec=10

[Install]
WantedBy=graphical-session.target
"""
    
    print("🔧 Para configurar inicio automático, ejecuta como root:")
    print(f"sudo tee /etc/systemd/system/snake-ai-frame.service << 'EOF'\n{service_content}EOF")
    print("sudo systemctl enable snake-ai-frame.service")
    print("sudo systemctl start snake-ai-frame.service")

def main():
    """Función principal que integra el botón con el cuadro evolutivo"""
    
    print("🖼️🔘 Snake AI - Cuadro Evolutivo con Botón Físico")
    print("=" * 50)
    
    # Configurar Raspberry Pi si está disponible
    if RASPBERRY_PI_AVAILABLE:
        setup_raspberry_pi_optimizations()
    
    try:
        # Importar y crear el cuadro evolutivo
        from evolutionary_frame import EvolutionaryFrame
        
        frame = EvolutionaryFrame()
        
        # Crear controlador de botón
        controller = FrameController(frame) if RASPBERRY_PI_AVAILABLE else None
        
        print("🚀 Sistema iniciado - presiona el botón para comenzar")
        
        # Bucle principal con control de botón
        last_led_update = time.time()
        
        try:
            while frame.running:
                # Actualizar frame
                current_time = time.time()
                
                # Procesar eventos pygame
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        frame.running = False
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_SPACE:
                            frame.handle_button_press()
                        elif event.key == pygame.K_q:
                            frame.running = False
                        elif event.key == pygame.K_r:
                            frame.reset_training()
                        elif event.key == pygame.K_s:
                            frame.save_session()
                    elif event.type == pygame.KEYUP:
                        if event.key == pygame.K_SPACE:
                            frame.button_pressed = False
                
                # Actualizar LED cada segundo
                if controller and current_time - last_led_update > 1.0:
                    controller.update_led_status()
                    last_led_update = current_time
                
                # Actualizar frame
                if frame.training_active and not frame.training_paused:
                    frame.train_one_generation()
                
                if frame.demo_game and frame.current_ai:
                    frame.update_demo_game()
                
                # Renderizado
                frame.screen.fill(frame.colors['background'])
                frame.draw_game()
                frame.draw_stats_panel()
                
                pygame.display.flip()
                frame.clock.tick(30)
                
        except KeyboardInterrupt:
            print("\n🛑 Interrumpido por el usuario")
        
        # Limpieza
        if controller:
            controller.cleanup()
        
        frame.save_session()
        if frame.demo_game:
            frame.demo_game.close()
        pygame.quit()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    print("👋 Cuadro Evolutivo cerrado")

if __name__ == "__main__":
    # Mostrar información del servicio systemd
    create_systemd_service()
    print("\n" + "="*50)
    
    main()