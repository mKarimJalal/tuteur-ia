"""
Sécurité de l'accès enfant : NIP haché, sessions à durée limitée,
blocage après plusieurs essais ratés et filtrage des adresses du réseau local.
"""
import hashlib
import hmac
import ipaddress
import secrets
import threading
import time

from config import ALLOWED_NETWORKS, SESSION_TTL_MINUTES

PBKDF2_ITERATIONS = 200_000
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_SECONDS = 300


def hash_pin(pin: str, iterations: int = PBKDF2_ITERATIONS) -> str:
    """Retourne une empreinte « pbkdf2_sha256$itérations$sel$hash »."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), iterations)
    return f"pbkdf2_sha256${iterations}${salt}${digest.hex()}"


def verify_pin(pin: str, stored: str) -> bool:
    """Compare un NIP à son empreinte, en temps constant."""
    try:
        algo, iterations, salt, expected = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", pin.encode(), bytes.fromhex(salt), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), expected)
    except (ValueError, TypeError):
        return False


def ip_allowed(host: str | None) -> bool:
    """Vrai si l'adresse du client fait partie des réseaux autorisés (LAN)."""
    if not host:
        return False
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        # Client de test (TestClient) ou nom non résolu
        return host in {"testclient", "localhost"}
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return any(ip in net for net in ALLOWED_NETWORKS if net.version == ip.version)


class SessionStore:
    """Sessions en mémoire (un seul serveur, un seul enfant)."""

    def __init__(self, ttl_minutes: int = SESSION_TTL_MINUTES):
        self.ttl = ttl_minutes * 60
        self._sessions: dict[str, float] = {}
        self._failures: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    # --- Blocage après essais ratés ---
    def is_locked(self, client: str) -> bool:
        now = time.time()
        with self._lock:
            recent = [t for t in self._failures.get(client, []) if now - t < LOCKOUT_SECONDS]
            self._failures[client] = recent
            return len(recent) >= MAX_FAILED_ATTEMPTS

    def record_failure(self, client: str) -> None:
        with self._lock:
            self._failures.setdefault(client, []).append(time.time())

    def reset_failures(self, client: str) -> None:
        with self._lock:
            self._failures.pop(client, None)

    # --- Jetons de session ---
    def create(self) -> str:
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._sessions[token] = time.time() + self.ttl
        return token

    def valid(self, token: str | None) -> bool:
        if not token:
            return False
        now = time.time()
        with self._lock:
            expiry = self._sessions.get(token)
            if expiry is None:
                return False
            if expiry < now:
                del self._sessions[token]
                return False
            return True

    def revoke(self, token: str) -> None:
        with self._lock:
            self._sessions.pop(token, None)
