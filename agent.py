"""
Mode console du tuteur (tests sans tablette).
L'interface principale est maintenant le serveur web : python server.py

Usage :
    python agent.py "Je comprends pas 3/4 + 1/2"
    python agent.py --wav question.wav
"""
import argparse

import backend
from config import validate_secrets


def ask(question: str) -> str:
    messages, model = backend.prepare(question, [])
    print(f"🧠 Modèle : {model}")
    reply = ""
    for token in backend.stream_reply(messages, model):
        print(token, end="", flush=True)
        reply += token
    print()
    return reply


def main():
    parser = argparse.ArgumentParser(description="Tuteur IA - mode console")
    parser.add_argument("question", nargs="?", help="Question en texte")
    parser.add_argument("--wav", help="Fichier WAV 16 kHz à transcrire puis envoyer")
    args = parser.parse_args()

    validate_secrets(strict=False)
    if args.wav:
        question = backend.transcribe(args.wav)
        print(f"🗣️ Transcription : {question}")
    else:
        question = args.question or input("Question : ")
    ask(question)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Agent arrêté")
