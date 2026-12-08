# Runbook — Tuteur IA (client-serveur)

## 🚀 Démarrage

```bash
source venv/bin/activate
# 1. LM Studio : charger Phi-4 et démarrer le serveur local (port 1234)
#    Interface : onglet Developer → Start Server, « Serve on Local Network » DÉSACTIVÉ
#    Sans interface : lms server start --port 1234
# 2. (Optionnel) Obsidian ouvert si USE_OBSIDIAN_API=1
# 3. Serveur du tuteur
python server.py
```

Sur la tablette : ouvrir `https://<ip-du-serveur>:8443`, puis « Ajouter à l'écran
d'accueil » (Safari) ou « Installer l'application » (Chrome).

## 📋 Commandes essentielles

| Action | Commande |
|--------|----------|
| Démarrer le serveur | `python server.py` |
| Tester sans modèles | `TUTOR_MOCK=1 python server.py` |
| Vérifier la config | `python config.py` |
| État du serveur | `curl -k https://localhost:8443/health` |
| Générer le NIP | `python hash_pin.py` |
| Lire le journal parental | `python parent_log.py --last 20` |
| Ré-indexer les notes | `python index_vault.py --force` |
| Sauvegarder | `python backup.py` (ou `--dest /media/disque`) |
| Restaurer | `python backup.py --restore backup/sauvegarde_….tar.gz` |
| Nettoyer | `python cleanup.py --dry-run` puis `python cleanup.py` |
| Monitorer | `python monitor.py --interval 60 --log ressources.csv` |
| Tests | `pip install -r requirements-dev.txt && pytest tests` |

## 🔒 HTTPS avec mkcert (obligatoire pour le micro)

Le navigateur n'autorise le micro que dans un contexte sécurisé (HTTPS ou localhost).

```bash
mkcert -install                       # crée l'autorité locale sur le serveur
mkcert -cert-file certs/tuteur.pem -key-file certs/tuteur-key.pem \
       192.168.1.50 tuteur.local localhost     # remplacer par l'IP du serveur
mkcert -CAROOT                        # dossier contenant rootCA.pem
```

Installer `rootCA.pem` (jamais `rootCA-key.pem`) sur la tablette :
- **iPad** : envoyer le fichier, installer le profil (Réglages → Profil téléchargé), puis
  Réglages → Général → Informations → Réglages des certificats → activer la confiance totale.
- **Android** : Paramètres → Sécurité → Chiffrement et identifiants → Installer un certificat → Certificat CA.

Réserver une adresse IP fixe au serveur dans le routeur (bail DHCP), sinon le certificat
ne correspondra plus après un changement d'adresse.

## 🧱 Pare-feu et exposition réseau

| Service | Écoute | Accessible depuis |
|---------|--------|-------------------|
| API du tuteur | 0.0.0.0:8443 | réseau local seulement (pare-feu + ALLOWED_NETWORKS) |
| LM Studio | 127.0.0.1:1234 (avec Docker : voir `docker/LISEZMOI.md`) | le serveur lui-même |
| Obsidian Local REST API | 127.0.0.1:27124 | le serveur lui-même |
| whisper-server, ChromaDB (Docker) | réseau Docker interne | les conteneurs |

- **Aucune redirection de port** sur le routeur et UPnP désactivé.
- Linux (ufw) :
  ```bash
  sudo ufw default deny incoming
  sudo ufw allow from 192.168.1.0/24 to any port 8443 proto tcp   # adapter au réseau
  sudo ufw enable
  ```
- Windows (PowerShell admin) :
  ```powershell
  New-NetFirewallRule -DisplayName "Tuteur IA" -Direction Inbound -Protocol TCP `
    -LocalPort 8443 -RemoteAddress LocalSubnet -Action Allow -Profile Private
  ```
- Vérifier ce qui écoute : `ss -ltnp` (Linux) ou `netstat -an | findstr LISTEN` (Windows).
  Le port 1234 doit apparaître sur 127.0.0.1, pas 0.0.0.0.

### Accès à distance (optionnel)

Seulement par un réseau privé comme Tailscale : ajouter `100.64.0.0/10` à
`ALLOWED_NETWORKS` et utiliser les certificats HTTPS de Tailscale. Jamais de port ouvert
sur Internet.

## 👪 Journal parental

Chaque échange est ajouté à `logs/journal_parental_AAAA-MM.jsonl` (date, type,
question, réponse, latence). Conservation : `PARENT_LOG_RETENTION_DAYS` (180 jours par
défaut). L'audio de l'enfant est supprimé dès la transcription.

## 🚨 Dépannage

### La tablette affiche « Micro indisponible »
La page n'est pas en HTTPS ou le certificat n'est pas approuvé : voir mkcert ci-dessus.

### /health indique `"llm": false`
LM Studio n'est pas démarré ou le modèle n'est pas chargé. Vérifier `LLM_API_BASE` et
`LOCAL_MODEL` (nom exact affiché par LM Studio).

### Out of Memory
1. Passer à une quantification plus légère (Q4_K_M) dans LM Studio
2. Réduire la longueur de contexte à 4096
3. Passer Whisper à `base` ou `small`
4. En développement, utiliser Phi-4-mini

### Latence > 5 s
1. Vérifier que Phi-4 tourne sur le GPU (LM Studio → GPU offload)
2. Mesurer : `python monitor.py --interval 5`
3. Réponses plus courtes (le prompt limite déjà à 3 ou 4 phrases)

### « NIP incorrect » en boucle
Après 5 essais, blocage de 5 minutes. Régénérer au besoin : `python hash_pin.py`.
