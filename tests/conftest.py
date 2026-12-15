import os
import shutil
import tempfile
from pathlib import Path
import pytest
import pytest_asyncio

_TEST_DB_PATH = Path(__file__).resolve().parent.parent / "test_voiceops.db"
_USING_DEFAULT_DB = "DATABASE_URL" not in os.environ
if _USING_DEFAULT_DB:
    os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TEST_DB_PATH.as_posix()}"

_TEST_STORAGE_DIR = None
if "STORAGE_DIR" not in os.environ:
    _TEST_STORAGE_DIR = tempfile.mkdtemp(prefix="voiceops_test_storage_")
    os.environ["STORAGE_DIR"] = _TEST_STORAGE_DIR


@pytest_asyncio.fixture(scope="session", autouse=True)
async def cleanup_test_artifacts():
    yield
    from backend.app.database import engine
    await engine.dispose()

    if _TEST_STORAGE_DIR and os.path.exists(_TEST_STORAGE_DIR):
        shutil.rmtree(_TEST_STORAGE_DIR, ignore_errors=True)

    if _USING_DEFAULT_DB:
        for suffix in ("", "-shm", "-wal"):
            candidate = Path(f"{_TEST_DB_PATH}{suffix}")
            if candidate.exists():
                try:
                    candidate.unlink()
                except OSError:
                    pass
