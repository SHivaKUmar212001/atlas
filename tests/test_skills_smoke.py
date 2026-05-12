import pytest
from atlas.skills.base import Skill, SkillManifest


class DummySkill(Skill):
    manifest = SkillManifest(
        name="test.dummy",
        description="A test skill",
        parameters={"type": "object", "properties": {"msg": {"type": "string"}}},
        risk="safe",
    )

    async def run(self, msg: str = "hello") -> dict:
        return {"echo": msg}


@pytest.mark.asyncio
async def test_dummy_skill_run():
    skill = DummySkill()
    result = await skill.run(msg="world")
    assert result == {"echo": "world"}


@pytest.mark.asyncio
async def test_dummy_skill_dry_run():
    skill = DummySkill()
    result = await skill.dry_run(msg="test")
    assert "test.dummy" in result


def test_skill_manifest_fields():
    skill = DummySkill()
    assert skill.manifest.name == "test.dummy"
    assert skill.manifest.risk == "safe"
    assert skill.manifest.requires_confirmation is False
