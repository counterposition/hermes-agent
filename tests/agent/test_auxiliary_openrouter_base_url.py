"""The auxiliary OpenRouter client keeps the configured endpoint, read through the profile scope."""

from unittest.mock import MagicMock, patch

import pytest

import agent.auxiliary_client as aux
from agent.auxiliary_client import resolve_provider_client


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for key in ("OPENROUTER_API_KEY", "OPENROUTER_BASE_URL", "OPENAI_BASE_URL", "OPENAI_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    aux._aux_unhealthy_until.clear()
    aux._aux_unhealthy_logged_at.clear()
    yield
    aux._aux_unhealthy_until.clear()
    aux._aux_unhealthy_logged_at.clear()


def test_resolve_provider_client_uses_openrouter_base_url_override(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "env-fallback-key")
    monkeypatch.setenv("OPENROUTER_BASE_URL", "https://aperture.example/v1")

    with patch("agent.auxiliary_client.OpenAI") as mock_openai:
        mock_openai.return_value = MagicMock(name="openrouter-client")
        client, _ = resolve_provider_client(provider="openrouter", explicit_api_key=None)

    assert client is not None
    mock_openai.assert_called_once()
    assert mock_openai.call_args.kwargs["base_url"] == "https://aperture.example/v1"


def test_openrouter_base_url_honors_profile_secret_scope(monkeypatch):
    """A multiplexed profile must not borrow another profile's endpoint."""
    from agent.secret_scope import reset_secret_scope, set_secret_scope

    monkeypatch.setenv("OPENROUTER_API_KEY", "process-key")
    monkeypatch.setenv("OPENROUTER_BASE_URL", "https://process-profile.example/v1")
    token = set_secret_scope({
        "OPENROUTER_API_KEY": "scoped-key",
        "OPENROUTER_BASE_URL": "https://scoped-profile.example/v1/",
    })
    try:
        with patch("agent.auxiliary_client.OpenAI") as mock_openai:
            mock_openai.return_value = MagicMock(name="openrouter-client")
            client, _ = resolve_provider_client(provider="openrouter")
    finally:
        reset_secret_scope(token)

    assert client is not None
    call_kwargs = mock_openai.call_args.kwargs
    assert call_kwargs["api_key"] == "scoped-key"
    assert call_kwargs["base_url"] == "https://scoped-profile.example/v1"
