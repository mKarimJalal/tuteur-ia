"""
Synthèse vocale via Kokoro (kokoro-onnx), côté serveur.
Le serveur ne joue plus le son : il produit un WAV envoyé à la tablette.
"""
import io

from config import KOKORO_LANG, KOKORO_MODEL, KOKORO_VOICE, KOKORO_VOICES

# Instance globale (chargée une seule fois)
_kokoro_instance = None


def get_kokoro():
    """Charge Kokoro en lazy loading."""
    global _kokoro_instance
    if _kokoro_instance is None:
        from kokoro_onnx import Kokoro

        if not KOKORO_MODEL.exists() or not KOKORO_VOICES.exists():
            raise FileNotFoundError(
                f"Modèle Kokoro non trouvé : {KOKORO_MODEL} / {KOKORO_VOICES}\n"
                "Téléchargez kokoro-v1.0.onnx et voices-v1.0.bin depuis : "
                "https://github.com/thewh1teagle/kokoro-onnx/releases"
            )
        _kokoro_instance = Kokoro(str(KOKORO_MODEL), str(KOKORO_VOICES))
    return _kokoro_instance


def synthesize_wav(text: str, voice: str = KOKORO_VOICE, speed: float = 1.0,
                   lang: str = KOKORO_LANG) -> bytes:
    """
    Convertit du texte en parole et retourne un fichier WAV (octets).

    Args:
        text: Texte à prononcer
        voice: Voix Kokoro (ff_siwis = voix française)
        speed: Vitesse de parole (1.0 = normal)
        lang: Code de langue Kokoro (fr-fr)
    """
    import soundfile as sf

    samples, sample_rate = get_kokoro().create(text, voice=voice, speed=speed, lang=lang)
    buf = io.BytesIO()
    sf.write(buf, samples, sample_rate, format="WAV", subtype="PCM_16")
    return buf.getvalue()


if __name__ == "__main__":
    from pathlib import Path
    Path("test_kokoro.wav").write_bytes(
        synthesize_wav("Bonjour! Qu'est-ce qu'on essaie de comprendre aujourd'hui?")
    )
    print("✅ test_kokoro.wav créé")
