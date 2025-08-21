# 🤖 Voice Controlled LLM (Full Local Mode)

This project is a real-time, 100% local and private voice-powered assistant. All models, from wake word detection to speech-to-text, language processing, and text-to-speech, run entirely on your own machine.

## Features

- **100% Local & Private:** No data ever leaves your machine. Works completely offline.
- **Wake Word Detection:** Hands-free activation using built-in or custom wake words (`pvporcupine`).
- **Local Speech-to-Text:** Transcription powered by `faster-whisper`.
- **Local Text-to-Speech:** Voice generation powered by `Coqui TTS`.
- **Local LLM:** Uses a local Ollama instance for conversation and reasoning.
- **Dynamic Silence Detection:** Automatically stops recording when you finish speaking.
- **Conversation Memory:** Remembers previous turns of the conversation.

## How it Works

1.  **👂 Wake Word Detection:** Listens for a wake word (e.g., "Computer").
2.  **🎤 Audio Recording:** Records your command after the wake word is detected.
3.  **📝 Speech-to-Text:** Transcribes the audio locally using `faster-whisper`.
4.  **🧠 Response Generation:** Sends the text to a local Llama 3 model via Ollama.
5.  **🔊 Text-to-Speech:** Converts the response back into speech locally using `Coqui TTS`.

## Setup

1.  **Clone the repository and navigate into it.**

2.  **Create and activate a virtual environment.**
    ```bash
    python -m venv .venv
    source .venv/bin/activate  # On Windows, use `.venv\Scripts\activate`
    ```

3.  **Install Dependencies.**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Set up PicoVoice API Key in `.env` file.**
    Create a file named `.env` in the project root. The only key you need is for the wake word engine:
    ```
    PICOVOICE_ACCESS_KEY="..."
    ```
    - Get this for free from the [PicoVoice Console](https://console.picovoice.ai/).

5.  **Install and Run Ollama.**
    - Follow the instructions on the [Ollama website](https://ollama.ai/) to download and install Ollama.
    - Pull the Llama 3 model: `ollama pull llama3`

6.  **First-Time Model Downloads:**
    The first time you run `python app.py`, the `faster-whisper` and `Coqui TTS` models will be downloaded to your machine. This may take some time and requires an internet connection for the initial download only.

## Creating a Custom Wake Word

(This section remains the same as before - follow the steps to create a `.ppn` file and update `config.py`)

## Usage

1.  **Run the application:**
    ```bash
    python app.py
    ```
2.  **Open the UI:** Open your web browser and navigate to the local URL provided (usually `http://127.0.0.1:7860`).
3.  **Say the wake word** and speak your command.