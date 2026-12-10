import pytest
from hypothesis import settings


settings.register_profile(
    "ci", derandomize=True, database=None, max_examples=20, deadline=None, stateful_step_count=10,
)
settings.load_profile("ci")


@pytest.fixture(autouse=True)
def isolated_home_and_git(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
