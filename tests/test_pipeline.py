"""
Tests unitaires : configuration, routeur, skills, prompts, sécurité.
"""
import pytest


def test_config_loads():
    from config import AGENT_MODE, OBSIDIAN_PORT, SERVER_PORT
    assert AGENT_MODE in ["local", "hybrid", "cloud"]
    assert isinstance(OBSIDIAN_PORT, int)
    assert isinstance(SERVER_PORT, int)


def test_router_local_mode_never_cloud(monkeypatch):
    import config
    from router import route_query
    monkeypatch.setattr(config, "AGENT_MODE", "local")
    assert route_query("Analyse ce document") == "agent-local"
    assert route_query("x" * 600) == "agent-local"


def test_router_hybrid_rules(monkeypatch):
    import config
    from router import route_query
    monkeypatch.setattr(config, "AGENT_MODE", "hybrid")
    assert route_query("Bonjour") == "agent-local"
    assert route_query("Analyse ce document") == "agent-cloud"
    assert route_query("x" * 600) == "agent-cloud"


def test_litellm_config_substitution():
    import config
    from router import load_litellm_config
    cfg = load_litellm_config()
    local = next(m for m in cfg["model_list"] if m["model_name"] == "agent-local")
    assert local["litellm_params"]["api_base"] == config.LLM_API_BASE
    assert "${" not in str(cfg)


def test_skills_registry():
    from skills.registry import SKILLS
    assert len(SKILLS) >= 3
    for skill in SKILLS:
        assert "name" in skill["function"]
        assert "parameters" in skill["function"]


def test_tutor_prompt_is_socratic():
    from prompts import tutor_system_prompt
    prompt = tutor_system_prompt()
    assert "JAMAIS la réponse finale" in prompt
    assert "français" in prompt


def test_pin_hash_and_verify():
    from security import hash_pin, verify_pin
    stored = hash_pin("1234", iterations=1000)
    assert verify_pin("1234", stored)
    assert not verify_pin("9999", stored)
    assert not verify_pin("1234", "invalide")


def test_ip_filter():
    from security import ip_allowed
    assert ip_allowed("192.168.1.20")
    assert ip_allowed("127.0.0.1")
    assert not ip_allowed("8.8.8.8")


def test_obsidian_write_restricted():
    from obsidian_client import ObsidianClient
    client = ObsidianClient()
    with pytest.raises(PermissionError):
        client._check_write_path("Journal/prive.md")
    with pytest.raises(PermissionError):
        client._check_write_path("Tuteur/../secret.md")


def test_markdown_split():
    pytest.importorskip("chromadb")
    from index_vault import split_markdown
    chunks = split_markdown("# A\n" + "texte\n" * 400 + "# B\nfin")
    assert len(chunks) >= 3
    assert all(len(c) <= 1000 for c in chunks)
