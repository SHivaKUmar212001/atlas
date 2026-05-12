import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from atlas.core.audit import AuditLog


@pytest.fixture
def mock_audit(tmp_path):
    return AuditLog(tmp_path / "test_audit.db")


def test_audit_log_and_chain(mock_audit):
    mock_audit.log("test.action1", {"key": "val1"})
    mock_audit.log("test.action2", {"key": "val2"})

    rows = mock_audit._conn.execute("SELECT * FROM audit ORDER BY id").fetchall()
    assert len(rows) == 2
    assert rows[0][5] == "genesis"
    assert rows[1][5] == rows[0][6]


def test_audit_hash_chain_integrity(mock_audit):
    mock_audit.log("a", {"x": 1})
    mock_audit.log("b", {"y": 2})
    mock_audit.log("c", {"z": 3})

    rows = mock_audit._conn.execute(
        "SELECT prev_hash, row_hash FROM audit ORDER BY id"
    ).fetchall()

    assert rows[0][0] == "genesis"
    for i in range(1, len(rows)):
        assert rows[i][0] == rows[i - 1][1]


def test_config_loads():
    with patch("atlas.core.config._find_config") as mock_find:
        import tempfile, os
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            f.write('[llm]\nprimary = "claude"\n')
            f.flush()
            mock_find.return_value = type("P", (), {"exists": lambda s: True, "__str__": lambda s: f.name})()

            from pathlib import Path
            mock_find.return_value = Path(f.name)

            from atlas.core.config import AtlasConfig
            cfg = AtlasConfig.load()
            assert cfg.llm.primary == "claude"
            os.unlink(f.name)


def test_skill_registry_discovers():
    from atlas.skills.registry import SkillRegistry
    registry = SkillRegistry()
    registry.discover()
    tools = registry.tool_definitions()
    assert isinstance(tools, list)
