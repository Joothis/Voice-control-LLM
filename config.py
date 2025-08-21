"""
Configuration file for the Voice Assistant application.
"""

# --- Wake Word Configuration ---
# To use a custom wake word, set CUSTOM_KEYWORD_PATH to the path of your .ppn file.
# When this is set, it will override the built-in WAKE_WORDS.
CUSTOM_KEYWORD_PATH = None

# If CUSTOM_KEYWORD_PATH is None, the app will use these built-in keywords.
WAKE_WORDS = ["computer", "jarvis"]


# --- Audio Recording Configuration ---
SILENCE_THRESHOLD = 300
SILENCE_DURATION_SECONDS = 2.0
MAX_RECORDING_SECONDS = 15


# --- Local Model Configuration ---

# Faster-Whisper model size. Options: tiny, tiny.en, base, base.en, small, small.en, 
# medium, medium.en, large-v1, large-v2, large-v3. 
# Larger models are more accurate but slower and use more resources.
WHISPER_MODEL_SIZE = "base.en"

# Coqui TTS model. See https://github.com/coqui-ai/TTS/blob/dev/TTS/tts/configs/config.json for options
# A good English default is "tts_models/en/ljspeech/vits"
TTS_MODEL_NAME = "tts_models/en/ljspeech/vits"

# Ollama model name
OLLAMA_MODEL = "llama3"
