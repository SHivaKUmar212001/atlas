import pytest
from unittest.mock import AsyncMock, patch

from atlas.core.permissions import PermissionGate, PermissionDenied


@pytest.fixture
def gate():
    with patch("atlas.core.permissions.get_config") as mock_cfg:
        cfg = mock_cfg.return_value
        cfg.permissions.auto_allow_safe = True
        cfg.permissions.auto_allow_writes = False
        cfg.permissions.auto_allow_destructive = False
        cfg.permissions.remember_domain_grants = True
        yield PermissionGate()


@pytest.mark.asyncio
async def test_safe_auto_allowed(gate):
    result = await gate.check("files.read", "safe", {})
    assert result is True


@pytest.mark.asyncio
async def test_destructive_denied_without_callback(gate):
    with pytest.raises(PermissionDenied):
        await gate.check("shell.powershell", "destructive", {"command": "rm -rf /"})


@pytest.mark.asyncio
async def test_destructive_allowed_with_callback(gate):
    cb = AsyncMock(return_value=True)
    gate.set_confirm_callback(cb)
    result = await gate.check("shell.powershell", "destructive", {"command": "dir"})
    assert result is True
    cb.assert_called_once()


@pytest.mark.asyncio
async def test_remembered_grant(gate):
    cb = AsyncMock(return_value=True)
    gate.set_confirm_callback(cb)
    await gate.check("shell.powershell", "destructive", {"command": "dir"})
    await gate.check("shell.powershell", "destructive", {"command": "ls"})
    assert cb.call_count == 1
