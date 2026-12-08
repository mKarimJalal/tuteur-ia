"""
Client Python pour le plugin Obsidian « Local REST API ».
Le plugin écoute sur 127.0.0.1 par défaut : il n'est jamais exposé au réseau local.
Les écritures sont limitées au dossier OBSIDIAN_WRITE_FOLDER.
"""
from urllib.parse import quote

import requests
import urllib3

from config import OBSIDIAN_API_KEY, OBSIDIAN_HOST, OBSIDIAN_PORT, OBSIDIAN_WRITE_FOLDER

# Certificat auto-signé du plugin, en local seulement
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class ObsidianClient:
    def __init__(self, timeout: int = 10):
        self.base_url = f"https://{OBSIDIAN_HOST}:{OBSIDIAN_PORT}"
        self.headers = {"Authorization": f"Bearer {OBSIDIAN_API_KEY}"}
        self.timeout = timeout

    def _url(self, path: str) -> str:
        return f"{self.base_url}/vault/{quote(path.lstrip('/'))}"

    def _check_write_path(self, path: str) -> str:
        """Refuse toute écriture hors du dossier réservé au tuteur."""
        clean = path.lstrip("/")
        if ".." in clean.split("/") or not clean.startswith(OBSIDIAN_WRITE_FOLDER + "/"):
            raise PermissionError(
                f"Écriture refusée hors de {OBSIDIAN_WRITE_FOLDER}/ : {path}"
            )
        return clean

    def read_note(self, path: str) -> str:
        """Lit le contenu Markdown d'une note."""
        r = requests.get(self._url(path), headers=self.headers,
                         verify=False, timeout=self.timeout)
        r.raise_for_status()
        return r.text

    def write_note(self, path: str, content: str) -> bool:
        """Crée ou remplace une note (dossier du tuteur seulement)."""
        path = self._check_write_path(path)
        r = requests.put(self._url(path), data=content.encode("utf-8"),
                         headers={**self.headers, "Content-Type": "text/markdown"},
                         verify=False, timeout=self.timeout)
        return r.status_code in (200, 204)

    def append_to_note(self, path: str, content: str) -> bool:
        """Ajoute du contenu à la fin d'une note (créée au besoin)."""
        path = self._check_write_path(path)
        r = requests.post(self._url(path), data=content.encode("utf-8"),
                          headers={**self.headers, "Content-Type": "text/markdown"},
                          verify=False, timeout=self.timeout)
        return r.status_code in (200, 204)

    def note_exists(self, path: str) -> bool:
        r = requests.get(self._url(path), headers=self.headers,
                         verify=False, timeout=self.timeout)
        return r.status_code == 200

    def search(self, query: str) -> list:
        """Recherche plein texte de Obsidian."""
        r = requests.post(f"{self.base_url}/search/simple/",
                          params={"query": query, "maxResults": 10},
                          headers=self.headers, verify=False, timeout=self.timeout)
        r.raise_for_status()
        return r.json()


if __name__ == "__main__":
    client = ObsidianClient()
    client.write_note(f"{OBSIDIAN_WRITE_FOLDER}/test_agent.md",
                      "# Test\n\nCeci est un test de l'API.")
    print(f"✅ Note {OBSIDIAN_WRITE_FOLDER}/test_agent.md créée avec succès !")
