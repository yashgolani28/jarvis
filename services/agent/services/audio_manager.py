import pyaudio
import threading
import queue
import numpy as np

class AudioManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(AudioManager, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        
        self.p = pyaudio.PyAudio()
        self.stream = None
        self.subscribers = []
        self.subscriber_lock = threading.Lock()
        self.is_running = False
        self.CHUNK = 1024
        self.RATE = 16000
        self._initialized = True
        self._cuda_available = None

    def is_cuda_available(self):
        if self._cuda_available is not None:
            return self._cuda_available
        
        # Check ONNX Runtime first as it's our primary inference engine
        try:
            import onnxruntime as ort
            providers = ort.get_available_providers()
            if "CUDAExecutionProvider" in providers:
                self._cuda_available = True
                return True
        except ImportError:
            pass

        # Fallback to torch check
        try:
            import torch
            self._cuda_available = torch.cuda.is_available()
            return self._cuda_available
        except ImportError:
            self._cuda_available = False
            return False



    @property
    def pyaudio_instance(self):
        return self.p

    def start(self):
        with self._lock:
            if self.is_running:
                return
            
            self.is_running = True
            try:
                self.stream = self.p.open(
                    format=pyaudio.paInt16,
                    channels=1,
                    rate=self.RATE,
                    input=True,
                    frames_per_buffer=self.CHUNK
                )
                threading.Thread(target=self._run, daemon=True).start()
                print(f"AudioManager: Background recording started at {self.RATE}Hz")
            except Exception as e:
                print(f"AudioManager: Failed to start recording: {e}")
                self.is_running = False

    def stop(self):
        self.is_running = False
        if self.stream:
            try:
                self.stream.stop_stream()
                self.stream.close()
            except:
                pass
            self.stream = None

    def subscribe(self):
        """Returns a queue.Queue that will receive audio chunks."""
        q = queue.Queue(maxsize=200)
        with self.subscriber_lock:
            self.subscribers.append(q)
        return q

    def unsubscribe(self, q):
        with self.subscriber_lock:
            if q in self.subscribers:
                self.subscribers.remove(q)

    def _run(self):

        while self.is_running:
            try:
                if self.stream is None:
                    break
                data = self.stream.read(self.CHUNK, exception_on_overflow=False)
                with self.subscriber_lock:
                    for q in self.subscribers:
                        try:
                            if q.full():
                                q.get_nowait() # Drop oldest if consumer is slow
                            q.put_nowait(data)
                        except:
                            pass
            except Exception as e:
                if self.is_running:
                    print(f"AudioManager loop error: {e}")
                break

audio_manager = AudioManager()
