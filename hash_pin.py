"""
Génère l'empreinte du NIP de l'enfant pour CHILD_PIN_HASH dans .env.
Le NIP en clair n'est jamais enregistré.

Usage : python hash_pin.py
"""
import getpass

from security import hash_pin

if __name__ == "__main__":
    pin = getpass.getpass("NIP de l'enfant (4 à 8 chiffres) : ")
    if not pin.isdigit() or not 4 <= len(pin) <= 8:
        raise SystemExit("❌ Le NIP doit contenir de 4 à 8 chiffres.")
    if getpass.getpass("Confirmez le NIP : ") != pin:
        raise SystemExit("❌ Les deux NIP ne correspondent pas.")
    print("\nCopiez cette ligne dans .env :\n")
    print(f"CHILD_PIN_HASH={hash_pin(pin)}")
