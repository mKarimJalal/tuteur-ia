# Guide de mise en place

Deux étapes :
- **Étape A** : développement sur ta machine actuelle, testée depuis la tablette sur le réseau local.
- **Étape B** : achat d'un serveur dédié, puis migration (git clone + restauration de la sauvegarde).

Le code vit dans GitHub dès le premier jour : une machine perdue ne doit plus effacer le travail.

---

## Étape A — Machine actuelle

### A1. Dépôt et environnement
```bash
python bootstrap_project_reseau.py tuteur-ia
cd tuteur-ia
git init && git add . && git commit -m "Squelette client-serveur"
git remote add origin git@github.com:<ton-compte>/tuteur-ia.git   # dépôt privé au début
git push -u origin main
python -m venv venv && source venv/bin/activate   # Windows : venv\Scripts\activate
pip install -r requirements-min.txt                # suffisant pour le mode factice
cp .env.example .env
```

### A2. Premier test sans modèles (tablette incluse)
```bash
TUTOR_MOCK=1 SERVER_HOST=0.0.0.0 python server.py   # Windows : set TUTOR_MOCK=1
```
Sur la tablette : `http://<ip-de-la-machine>:8443` → NIP `0000` → le texte s'affiche en
continu. Le micro exige HTTPS : passer à A3.

### A3. HTTPS local et NIP
- Créer les certificats avec mkcert (voir `runbook.md`) et installer `rootCA.pem` sur la tablette.
- `python hash_pin.py` → copier `CHILD_PIN_HASH=...` dans `.env`.
- Ouvrir le port 8443 au réseau local seulement (pare-feu, voir `runbook.md`).

### A4. LM Studio + Phi-4
1. Installer LM Studio, télécharger Phi-4 (quantification Q4_K_M; Phi-4-mini si la machine est juste).
2. Developer → Start Server sur le port 1234, **sans** « Serve on Local Network ».
3. Dans `.env` : `LOCAL_MODEL=` le nom exact du modèle affiché par LM Studio.
4. `pip install -r requirements.txt`, puis `python agent.py "Je comprends pas 3/4 + 1/2"`.

### A5. whisper.cpp
```bash
git clone https://github.com/ggml-org/whisper.cpp.git
cd whisper.cpp
cmake -B build
cmake --build build -j --config Release
sh ./models/download-ggml-model.sh small
cd ..
python transcribe.py whisper.cpp/samples/jfk.wav
```

### A6. Kokoro
Télécharger `kokoro-v1.0.onnx` et `voices-v1.0.bin` depuis
https://github.com/thewh1teagle/kokoro-onnx/releases dans `models/kokoro/`.
Voix française : `KOKORO_VOICE=ff_siwis`, `KOKORO_LANG=fr-fr`. Test : `python speak.py`.

### A7. Notes Obsidian et RAG
- `OBSIDIAN_VAULT_PATH` = dossier du coffre (copie ou synchronisation sur le serveur).
- `python index_vault.py --force`.
- Optionnel : plugin « Local REST API » + `USE_OBSIDIAN_API=1` pour écrire dans `Tuteur/`.

### A8. Vérifications avant de continuer
- `pytest tests` passe.
- La tablette : NIP, question écrite, question vocale, réponse lue à voix haute.
- `python parent_log.py` montre les échanges.
- `python backup.py` crée une archive + `.sha256`; copie-la hors de la machine.

---

## Étape B — Serveur dédié

### B1. Choisir la machine
Repères (sans modèle précis) : Phi-4 quantifié ≈ 9 Go; GPU avec 12 Go de VRAM ou plus
(16 idéalement) ou mémoire unifiée de 24 Go ou plus; 16 Go de RAM au minimum (32 conseillés);
SSD de 500 Go ou plus; silencieux, toujours allumé, branché en Ethernet; Linux de préférence.
Comparer avec les latences mesurées à l'étape A (`monitor.py`, journal parental).

### B2. Préparer le serveur
```bash
sudo useradd --system --create-home --home-dir /opt/tuteur tuteur
sudo -u tuteur git clone git@github.com:<ton-compte>/tuteur-ia.git /opt/tuteur
cd /opt/tuteur && sudo -u tuteur python3 -m venv venv
sudo -u tuteur venv/bin/pip install -r requirements.txt
```
Installer LM Studio (ou son mode sans interface `lms`), Phi-4, whisper.cpp et Kokoro comme
à l'étape A : les modèles se retéléchargent, ils ne sont pas dans les sauvegardes.

### B3. Restaurer les données
```bash
scp backup/sauvegarde_….tar.gz* tuteur@<serveur>:/opt/tuteur/backup/
sudo -u tuteur venv/bin/python backup.py --restore backup/sauvegarde_….tar.gz
```
Recréer `.env` depuis `.env.example` et ton gestionnaire de mots de passe (NIP haché,
clés). Refaire les certificats mkcert pour la nouvelle IP et les réinstaller sur la tablette.

### B4. Lancer en service (au choix)
- **systemd** :
  ```bash
  sudo cp deploy/tuteur.service deploy/tuteur-backup.* /etc/systemd/system/
  sudo systemctl daemon-reload
  sudo systemctl enable --now tuteur tuteur-backup.timer
  ```
- **Docker** : depuis le dossier des générateurs, `python add_docker_reseau.py /opt/tuteur`, puis `make up` (ou `docker/start.sh`)
  (voir `docker/LISEZMOI.md`, dont la note sur LM Studio et le réseau Docker).

### B5. Recette
Même liste qu'en A8, plus : redémarrer le serveur et vérifier que le tuteur revient seul;
faire un test de restauration sur une autre machine au moins une fois.
