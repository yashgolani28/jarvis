import asyncio
import os
from dotenv import load_dotenv

# Ensure we have the environment for HF but also the local paths
os.environ["HF_HUB_OFFLINE"] = "0"
load_dotenv()

from services.voice_engine import voice_engine

async def main():
    print("Testing voice_engine.speak with the new non-blocking logic...")
    await voice_engine.speak("This is Jarvis. I am now speaking in both speech and text.")
    print("Speak command finished. Check if you heard audio.")

if __name__ == "__main__":
    asyncio.run(main())
