import os
from utils.file_utils import ensure_dir
from utils.settings import settings


def _latest_path() -> str:
    ensure_dir(settings.data_dir)
    return os.path.join(settings.data_dir, "latest_resume.txt")


def set_latest_resume_id(resume_id: str) -> None:
    with open(_latest_path(), "w", encoding="utf-8") as f:
        f.write(resume_id)


def get_latest_resume_id() -> str | None:
    path = _latest_path()
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            val = (f.read() or "").strip()
        return val or None
    except Exception:
        return None
