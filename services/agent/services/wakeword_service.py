import os
import numpy as np
import pyaudio
import openwakeword
from openwakeword.model import Model
import threading
import asyncio
from typing import Callable
from services.audio_manager import audio_manager

class WakeWordService:
    def __init__(self, callback: Callable):
        self.callback = callback
        self.loop = asyncio.get_event_loop()
        self.is_running = False

        self.chunk_size = 1280
        self.format = pyaudio.paInt16
        self.channels = 1
        self.rate = 16000
        
        try:
            self.oww_model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
            self.target_wakeword = "hey_jarvis"
        except Exception as e:
            print(f"Warning: Failed to load 'hey_jarvis' model. Wake word service disabled. ({e})")
            self.oww_model = None
            self.target_wakeword = None
            
        self.p = audio_manager.pyaudio_instance
        self.audio_q = None
        self.thread = None

    def start(self):
        if self.is_running or self.oww_model is None:
            return
        
        self.is_running = True
        self.audio_q = audio_manager.subscribe()
        
        self.thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.thread.start()
        print("Wake Word Service active: using shared audio stream...")

    def stop(self):
        self.is_running = False
        if self.audio_q:
            audio_manager.unsubscribe(self.audio_q)
            self.audio_q = None
        
        if self.thread and self.thread.is_alive():
            if threading.current_thread() != self.thread:
                self.thread.join(timeout=1.0)
        self.thread = None

    def _listen_loop(self):
        print("Wake Word Loop started.")
        while self.is_running:
            try:
                if self.audio_q is None:
                    print("Wake Word Error: audio_q is None")
                    break
                # Get data from shared queue
                data = self.audio_q.get(timeout=1.0)
                audio_data = np.frombuffer(data, dtype=np.int16)
                
                # Check for audio energy to see if we're even getting sound
                energy = np.abs(audio_data).mean()
                if energy < 5: # Very silent
                   # Still pass it through but we know it's quiet
                   pass

                # If no model loaded, skip
                if self.oww_model is None:
                    continue

                prediction = self.oww_model.predict(audio_data)
                
                for mdl in self.oww_model.prediction_buffer.keys():
                    if "hey_jarvis" in mdl:
                        score = list(self.oww_model.prediction_buffer[mdl])[-1]
                        # Lowered threshold slightly and added debug prints
                        if score > 0.4:
                            print(f"DEBUG: Wake word '{mdl}' score: {score:.4f} (Energy: {energy:.1f})")
                        if score > 0.48: # Slightly more sensitive
                            print(f"Wake word detected! Score: {score:.4f}")
                            self._trigger_callback()
            except Exception as e:
                if self.is_running:
                    print(f"Wake word loop error: {e}")
                break
        print("Wake Word Loop stopped.")

    def _trigger_callback(self):
        if self.callback:
            if asyncio.iscoroutinefunction(self.callback):
                asyncio.run_coroutine_threadsafe(self.callback(), self.loop)
            else:
                self.loop.call_soon_threadsafe(self.callback)

