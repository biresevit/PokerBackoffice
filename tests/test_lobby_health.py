"""Lobby health warnings: name why no PC can list the casino lobby (site 1006, 2026-11-28: expired API key)."""
from datetime import datetime, timedelta, timezone

from backoffice.store import lobby_error_message, lobby_warning, machine_health

NOW = lambda: datetime.now(timezone.utc).replace(tzinfo=None)


def machine(**kw):
    return {"id": 1030, "name": "PC", "ready": True, "heartbeat": NOW(), "enabled": True, **kw}


def test_a_reported_expired_api_key_becomes_a_plain_machine_warning():
    row = machine_health(machine(lobby_error="API_KEY_EXPIRED", lobby_error_seen=NOW(),
                                 lobby_error_since=NOW() - timedelta(minutes=130)))
    assert row["lobby_error"]["code"] == "API_KEY_EXPIRED"
    assert row["warnings"] == ["Lobby scan failing for 2 h 10 min: the casino's client API key for this site has expired, "
                               "so no seat can be confirmed (ring entries show 0) and no new tables are joined. "
                               "Ask the casino for a new key."]


def test_an_old_report_or_an_offline_pc_raises_no_lobby_warning():
    old = machine_health(machine(lobby_error="API_KEY_EXPIRED", lobby_error_seen=NOW() - timedelta(minutes=10)))
    offline = machine_health(machine(heartbeat=NOW() - timedelta(minutes=10), lobby_error="API_KEY_EXPIRED",
                                     lobby_error_seen=NOW()))
    assert old["warnings"] == [] and old["lobby_error"] is None
    assert offline["warnings"] == [] and offline["lobby_error"] is None


def test_codes_map_to_their_cause():
    assert "rejects this site's client API key" in lobby_error_message("HTTP_401")
    assert "rate-limiting" in lobby_error_message("RATE_LIMIT_EXCEEDED")
    assert "does not answer" in lobby_error_message("SCAN_TIMEOUT")
    assert "refuses the lobby listing (WHATEVER)" in lobby_error_message("WHATEVER")


def test_a_stale_lobby_with_an_online_pc_warns_without_a_pc_report():
    pcs = [machine_health(machine())]
    warning = lobby_warning(pcs, NOW() - timedelta(minutes=125))
    assert warning["machine"] == "Lobby" and "has not been updated for 2 h 5 min" in warning["message"]
    assert lobby_warning(pcs, NOW() - timedelta(seconds=30)) is None
    # A disabled PC does not scan, and a PC that reports the cause already has its own warning.
    assert lobby_warning([machine_health(machine(enabled=False))], None) is None
    reported = [machine_health(machine(lobby_error="API_KEY_EXPIRED", lobby_error_seen=NOW()))]
    assert lobby_warning(reported, None) is None
