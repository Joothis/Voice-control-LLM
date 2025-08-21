import gradio as gr
from langchain_community.llms import Ollama
from langchain.chains import ConversationChain
from langchain.memory import ConversationBufferMemory
import os
from dotenv import load_dotenv
import logging
import tempfile
from typing import Generator, List, Tuple
import threading
import queue
import sounddevice as sd
import pvporcupine
import struct
import wave
import time
import math

# --- Local Imports ---
import config
from faster_whisper import WhisperModel
from TTS.api import TTS

# --- Configuration & Logging ---
load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# --- API Keys ---
PICOVOICE_ACCESS_KEY = os.getenv("PICOVOICE_ACCESS_KEY")

# --- Initialization ---
if not PICOVOICE_ACCESS_KEY:
    msg = "PICOVOICE_ACCESS_KEY not found in .env file."
    logging.error(msg)
    raise ValueError(msg)

# --- Initialize Local Models ---
try:
    logging.info("Loading local models...")
    llm = Ollama(model=config.OLLAMA_MODEL)
    
    logging.info(f"Loading Whisper model: {config.WHISPER_MODEL_SIZE}")
    whisper_model = WhisperModel(config.WHISPER_MODEL_SIZE, device="cpu", compute_type="int8")

    logging.info(f"Loading TTS model: {config.TTS_MODEL_NAME}")
    tts_model = TTS(model_name=config.TTS_MODEL_NAME, progress_bar=False)

    keyword_paths = None
    keywords = None
    active_keyword_display = ""
    if config.CUSTOM_KEYWORD_PATH and os.path.exists(config.CUSTOM_KEYWORD_PATH):
        keyword_paths = [config.CUSTOM_KEYWORD_PATH]
        active_keyword_display = os.path.basename(config.CUSTOM_KEYWORD_PATH).split('_')[0].capitalize()
        logging.info(f"Using custom wake word: {active_keyword_display}")
    else:
        keywords = config.WAKE_WORDS
        active_keyword_display = ", ".join([word.capitalize() for word in keywords])
        logging.info(f"Using built-in wake words: {active_keyword_display}")

    porcupine = pvporcupine.create(
        access_key=PICOVOICE_ACCESS_KEY,
        keyword_paths=keyword_paths,
        keywords=keywords
    )
    logging.info("Local models loaded successfully.")
except Exception as e:
    logging.error(f"Failed to initialize models: {e}")
    raise

# --- Shared State & Conversation ---
class AppState:
    def __init__(self):
        self.status = "LISTENING"
        self.audio_queue = queue.Queue()
        self.reset_memory()

    def reset_memory(self):
        self.memory = ConversationBufferMemory(return_messages=True)
        self.conversation = ConversationChain(llm=llm, memory=self.memory, verbose=True)

app_state = AppState()

# --- Wake Word Listener Thread ---
class WakeWordListener(threading.Thread):
    # ... (This class remains unchanged)
    def __init__(self, state):
        super().__init__()
        self.state = state
        self.daemon = True

    def run(self):
        pa = sd.InputStream(samplerate=porcupine.sample_rate, channels=1, dtype='int16', frames_per_buffer=porcupine.frame_length)
        pa.start()
        logging.info(f"Wake word listener started...")
        while True:
            pcm = pa.read(porcupine.frame_length)
            pcm = struct.unpack_from("h" * porcupine.frame_length, pcm[0])
            if self.state.status != "LISTENING":
                time.sleep(0.1)
                continue
            keyword_index = porcupine.process(pcm)
            if keyword_index >= 0:
                logging.info("Wake word detected!")
                self.state.status = "RECORDING"
                recorded_frames = []
                silence_start_time = None
                max_frames = int(config.MAX_RECORDING_SECONDS * porcupine.sample_rate / porcupine.frame_length)
                for _ in range(max_frames):
                    pcm_rec = pa.read(porcupine.frame_length)
                    frame_data = pcm_rec[0]
                    recorded_frames.append(frame_data)
                    rms = math.sqrt(sum([i**2 for i in struct.unpack_from("h" * porcupine.frame_length, frame_data)]) / porcupine.frame_length)
                    if rms < config.SILENCE_THRESHOLD:
                        if silence_start_time is None: silence_start_time = time.time()
                        elif time.time() - silence_start_time > config.SILENCE_DURATION_SECONDS: logging.info("Silence detected, stopping."); break
                    else: silence_start_time = None
                logging.info("Finished recording.")
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                    wav_path = f.name
                    with wave.open(wav_path, 'wb') as wf: wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(porcupine.sample_rate); wf.writeframes(b''.join(recorded_frames))
                    self.state.audio_queue.put(wav_path)
                self.state.status = "PROCESSING"

# --- Core AI Functions (Local) ---
def speech_to_text(audio_filepath: str) -> str:
    try:
        segments, _ = whisper_model.transcribe(audio_filepath, beam_size=5)
        transcription = " ".join([segment.text for segment in segments])
        logging.info(f"Transcription: {transcription}")
        return transcription
    except Exception as e:
        logging.error(f"STT failed: {e}")
        return "Error during transcription."

def text_to_speech(text: str) -> str:
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f: path = f.name
        tts_model.tts_to_file(text=text, file_path=path)
        logging.info(f"TTS audio saved to {path}")
        return path
    except Exception as e:
        logging.error(f"TTS failed: {e}")
        return ""

def run_conversation_turn(audio_filepath: str) -> Generator[Tuple[List[Tuple[str, str]], str], None, None]:
    # ... (This function remains unchanged)
    user_text = speech_to_text(audio_filepath)
    history = app_state.memory.chat_memory.messages
    tuples = [(history[i].content, history[i+1].content) for i in range(0, len(history), 2)]
    tuples.append((user_text, ""))
    yield tuples, None
    ai_response = ""
    for chunk in app_state.conversation.stream(input=user_text):
        ai_response += chunk['response']
        tuples[-1] = (user_text, ai_response)
        yield tuples, None
    audio_path = text_to_speech(ai_response)
    yield tuples, audio_path

# --- Gradio Interface & App Loop ---
def main_app():
    with gr.Blocks(theme=gr.themes.Soft(), title="Voice Assistant") as ui:
        gr.Markdown("# 🤖 Voice Assistant v2.0 (Full Local Mode)")
        gr.Markdown(f"Say **'{active_keyword_display}'** to activate. All models are running on your local machine.")
        with gr.Row():
            status_box = gr.Textbox(value=app_state.status, label="Status", interactive=False)
        chatbot = gr.Chatbot(label="Conversation", height=500)
        audio_output = gr.Audio(label="Assistant's Voice", autoplay=True, interactive=False)
        with gr.Row():
            clear_btn = gr.Button("Clear History")
        def clear_history():
            app_state.reset_memory()
            return [], None, "LISTENING"
        clear_btn.click(clear_history, outputs=[chatbot, audio_output, status_box])
        def ui_loop():
            while True:
                time.sleep(0.1)
                if not app_state.audio_queue.empty():
                    path = app_state.audio_queue.get()
                    yield gr.update(value="PROCESSING"), gr.update(), None
                    for history, audio_out in run_conversation_turn(path):
                        yield "PROCESSING", history, audio_out
                    app_state.status = "LISTENING"
                yield gr.update(value=app_state.status), gr.update(), gr.update()
        ui.load(ui_loop, outputs=[status_box, chatbot, audio_output], every=1)
    listener = WakeWordListener(app_state)
    listener.start()
    ui.launch(debug=True)

if __name__ == "__main__":
    main_app()