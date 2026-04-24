import os

from utils.file_utils import ensure_dir
from utils.settings import settings


def list_resume_ids() -> list[str]:
    ensure_dir(settings.faiss_indexes_root_dir)
    try:
        entries = os.listdir(settings.faiss_indexes_root_dir)
    except Exception:
        return []

    out: list[str] = []
    for name in entries:
        p = os.path.join(settings.faiss_indexes_root_dir, name)
        if os.path.isdir(p):
            out.append(name)

    out.sort(reverse=True)
    return out
