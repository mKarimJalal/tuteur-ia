"""
Test de sauvegarde puis restauration (sans Docker).
"""
import tarfile

import backup


def test_backup_excludes_env_and_models(tmp_path, monkeypatch):
    project = tmp_path / "projet"
    (project / "logs").mkdir(parents=True)
    (project / "logs" / "journal_parental_2026-11.jsonl").write_text("{}\n")
    (project / "chroma_db").mkdir()
    (project / "chroma_db" / "modele.onnx").write_text("lourd")
    (project / ".env").write_text("SECRET=1")
    (project / ".env.example").write_text("SECRET=")
    vault = tmp_path / "coffre"
    vault.mkdir()
    (vault / "maths.md").write_text("# Fractions")
    monkeypatch.setattr(backup, "BASE_DIR", project)
    monkeypatch.setattr(backup, "OBSIDIAN_VAULT_PATH", str(vault))

    archive = backup.create_backup(tmp_path / "sauvegardes", keep=2)
    names = tarfile.open(archive).getnames()
    assert "projet/logs/journal_parental_2026-11.jsonl" in names
    assert "projet/.env.example" in names
    assert "coffre/maths.md" in names
    assert not any(n.endswith(".env") or n.endswith(".onnx") for n in names)
    assert backup.verify(archive)
