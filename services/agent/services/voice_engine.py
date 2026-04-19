import os
import asyncio
import wave
import re
import numpy as np
import pyaudio
from faster_whisper import WhisperModel
from piper import PiperVoice
from typing import Optional, Callable
import time
from core.config import settings
from services.audio_manager import audio_manager

class VoiceEngine:
    def __init__(self):
        # Auto-detect device and use a better model for RTX 3050 Ti
        self.device = "cuda" if audio_manager.is_cuda_available() else "cpu"
        self.compute_type = "float16" if self.device == "cuda" else "int8"
        
        print(f"VoiceEngine using device: {self.device} ({self.compute_type})")
        
        # Upgrade to small.en for higher accuracy on GPU
        self.stt_model = WhisperModel(
            "small.en", 
            device=self.device, 
            compute_type=self.compute_type,
            download_root="models/stt"
        )

        self.tts_model_path = os.path.join("models", "tts", "en_US-lessac-medium.onnx")
        self.tts_config_path = self.tts_model_path + ".json"
        self.voice: Optional[PiperVoice] = None
        
        if os.path.exists(self.tts_model_path):
            self.voice = PiperVoice.load(self.tts_model_path, config_path=self.tts_config_path)

        self.p = audio_manager.pyaudio_instance
        self.speech_queue = None
        self.worker_task = None
        self._loop = None
        self._interrupt = False
        self.on_speech_start: Optional[Callable[[str], None]] = None

    async def _ensure_worker(self):

        """Lazily initialize the speech queue and worker task."""
        if self.speech_queue is None:
            self._loop = asyncio.get_running_loop()
            self.speech_queue = asyncio.Queue()
            self.worker_task = asyncio.create_task(self._speech_worker())

    async def _speech_worker(self):
        """Worker task that processes speech requests one by one."""
        while True:
            text, started, finished = await self.speech_queue.get()
            try:
                self._interrupt = False
                await self._loop.run_in_executor(None, self._speak_sync, text, started)
            except Exception as e:
                print(f"Error in speech worker: {e}")
                self._loop.call_soon_threadsafe(started.set)
            finally:
                self._loop.call_soon_threadsafe(finished.set)
                self.speech_queue.task_done()

    def _clean_text_for_speech(self, text: str) -> str:
        """Removes symbols and punctuation that shouldn't be spoken."""
        # Replace bullet points and common symbols with space or nothing
        text = re.sub(r'[*_\-#>`~\[\]{}()]', ' ', text)
        # Remove multiple spaces
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    async def speak(self, text: str):
        """Queues text to be spoken and returns events to track progress."""
        if not self.voice:
            print(f"TTS Model not loaded. Chat: {text}")
            return None, None

        # Clean text before queueing
        cleaned_text = self._clean_text_for_speech(text)
        if not cleaned_text:
            return None, None

        await self._ensure_worker()
        started = asyncio.Event()
        finished = asyncio.Event()
        self.speech_queue.put_nowait((cleaned_text, started, finished))
        return started, finished

    def stop(self):
        """Interrupts current speech and clears the queue."""
        self._interrupt = True
        if self.speech_queue:
            while not self.speech_queue.empty():
                try:
                    _, started, finished = self.speech_queue.get_nowait()
                    self._loop.call_soon_threadsafe(started.set)
                    self._loop.call_soon_threadsafe(finished.set)
                    self.speech_queue.task_done()
                except asyncio.QueueEmpty:
                    break
                except Exception as e:
                    print(f"Error clearing queue: {e}")
                    break

    def _speak_sync(self, text: str, started_event: asyncio.Event):
        import sounddevice as sd
        # Subscribe to audio for barge-in detection
        barge_in_q = audio_manager.subscribe()
        start_time = None
        noise_floor = 100.0
        
        try:
            print(f"Synthesizing: {text[:50]}...")
            
            # Using sounddevice for more stable playback on Windows
            with sd.RawOutputStream(
                samplerate=22050, # Typical Piper rate, adjusted per chunk if needed
                blocksize=1024,
                device=None, # System default
                channels=1,
                dtype='int16'
            ) as stream:
                start_time = time.time()
                # 0.2s pre-calibration silence
                time.sleep(0.2)
                stream.start()

                for chunk in self.voice.synthesize(text):
                    if self._interrupt:
                        break
                    
                    # Update samplerate if chunk differs
                    if chunk.sample_rate != stream.samplerate:
                        # For simplicity, we stick to the first rate or re-open, 
                        # but usually Piper is consistent.
                        pass

                    # Check barge-in queue
                    try:
                        while not barge_in_q.empty():
                            data = barge_in_q.get_nowait()
                            audio_data = np.frombuffer(data, dtype=np.int16)
                            energy = np.abs(audio_data).mean()

                            # Calibration (First 0.5s)
                            if time.time() - start_time < 0.5:
                                noise_floor = max(noise_floor, energy)
                                continue

                            # Dynamic Threshold (5x noise floor)
                            dynamic_threshold = max(noise_floor * 5.0, 5000)
                            
                            if energy > dynamic_threshold: 
                                print(f"DEBUG: Barge-in detected (energy: {energy:.2f}, threshold: {dynamic_threshold:.2f}). Interrupting...")
                                self._interrupt = True
                                break
                    except Exception:
                        pass

                    if self._interrupt:
                        print(f"Speech interrupted: '{text[:20]}...'")
                        break
                    
                    try:
                        # Notify frontend only once we start actual playback
                        if started_event and not started_event.is_set():
                            self._loop.call_soon_threadsafe(started_event.set)
                            if self.on_speech_start:
                                self._loop.call_soon_threadsafe(self.on_speech_start, text)
                        
                        stream.write(chunk.audio_int16_bytes)
                    except Exception as e:
                        print(f"Error writing to audio stream: {e}")
                        break
                
                # Small drain time
                time.sleep(0.1)
                
        except Exception as e:
            print(f"Error in _speak_sync: {e}")
            self._loop.call_soon_threadsafe(started_event.set)
        finally:
            audio_manager.unsubscribe(barge_in_q)


    def _play_wav_sync(self, file_path: str):
        try:
            wf = wave.open(file_path, 'rb')
            stream = self.p.open(format=self.p.get_format_from_width(wf.getsampwidth()),
                            channels=wf.getnchannels(),
                            rate=wf.getframerate(),
                            output=True)
            
            data = wf.readframes(1024)
            while len(data) > 0:
                if self._interrupt:
                    break
                stream.write(data)
                data = wf.readframes(1024)
            
            stream.stop_stream()
            stream.close()
            wf.close()
        except Exception as e:
            print(f"Error playing wav: {e}")

    async def listen(self, timeout: int = 10, silence_limit: float = 1.5, on_partial: Optional[Callable[[str], None]] = None) -> Optional[str]:
        """Records from mic until silence and transcribes."""
        self._ensure_loop()
        return await self._loop.run_in_executor(None, self._listen_sync, timeout, silence_limit, on_partial)

    def _ensure_loop(self):
        if self._loop is None:
            self._loop = asyncio.get_running_loop()

    def _listen_sync(self, timeout: int, silence_limit: float, on_partial: Optional[Callable[[str], None]] = None) -> Optional[str]:
        CHUNK = 1024
        RATE = 16000
        
        # Subscribe to shared stream
        audio_q = audio_manager.subscribe()
        
        print("LISTENING: Speak now (shared stream)...")
        frames = []
        silent_chunks = 0
        max_silent_chunks = int(silence_limit * RATE / CHUNK)
        max_total_chunks = int(timeout * RATE / CHUNK)
        
        started = False
        peak_energy = 0
        
        try:
            for i in range(max_total_chunks):
                try:
                    # Get data from shared queue
                    data = audio_q.get(timeout=1.0)
                    frames.append(data)
                    
                    # Simple energy threshold for silence detection
                    audio_data = np.frombuffer(data, dtype=np.int16)
                    energy = np.abs(audio_data).mean()
                    if energy > peak_energy:
                        peak_energy = energy
                    
                    if energy > 200: # Increased sensitivity (was 300)
                        if not started:
                            print(f"Speech detected (energy: {energy:.2f})")
                            started = True
                        silent_chunks = 0
                    else:
                        if started:
                            silent_chunks += 1
                            if silent_chunks > max_silent_chunks:
                                print("Silence detected, stopping...")
                                break
                    
                    # Periodic partial transcription
                    if i > 0 and i % 12 == 0 and started and on_partial:
                        temp_frames = b''.join(frames)
                        temp_np = np.frombuffer(temp_frames, dtype=np.int16).astype(np.float32) / 32768.0
                        # Use beam_size=1 for faster partial transcription
                        segments, _ = self.stt_model.transcribe(temp_np, beam_size=1)
                        partial_text = " ".join([segment.text for segment in segments]).strip()
                        if partial_text:
                            self._loop.call_soon_threadsafe(on_partial, partial_text)

                except Exception as e:
                    print(f"Error reading stream: {e}")
                    break
        
            print(f"Listening loop ended. Peak energy detected: {peak_energy:.2f}")
        finally:
            audio_manager.unsubscribe(audio_q)
        
        if not started or not frames:
            return None
            
        audio_bytes = b''.join(frames)
        audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        
        try:
            print("Transcribing final...")
            # Use beam_size=5 for the final accurate transcription
            segments, info = self.stt_model.transcribe(audio_np, beam_size=5, initial_prompt="Jarvis, I am speaking a command.")
            text = " ".join([segment.text for segment in segments]).strip()
            print(f"Transcribed: {text}")
            return text if text else None
        except Exception as e:
            print(f"Transcription error: {e}")
            return None

voice_engine = VoiceEngine()
