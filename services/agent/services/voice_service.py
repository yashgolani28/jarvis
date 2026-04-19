import pyttsx3
import speech_recognition as sr
from typing import Optional
import asyncio
from core.config import settings

class VoiceService:
    def __init__(self):
        self.engine = pyttsx3.init()
        self.recognizer = sr.Recognizer()
        self.is_listening = False

    def speak(self, text: str):
        def _speak():
            self.engine.say(text)
            self.engine.runAndWait()
        
        asyncio.get_event_loop().run_in_executor(None, _speak)

    async def listen(self) -> Optional[str]:
        def _listen():
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source)
                audio = self.recognizer.listen(source)
            try:
                return self.recognizer.recognize_google(audio)
            except sr.UnknownValueError:
                return None
            except sr.RequestError as e:
                return None

        return await asyncio.get_event_loop().run_in_executor(None, _listen)

voice_service = VoiceService()
