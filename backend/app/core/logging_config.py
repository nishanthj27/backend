import logging
import sys
from app.core.config import settings


def setup_logging():
    level = logging.DEBUG if not settings.is_production else logging.INFO
    fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

    logging.basicConfig(
        level=level,
        format=fmt,
        handlers=[
            logging.StreamHandler(sys.stdout),
        ],
    )

    # Silence noisy libraries (especially HTTP/2 header debug dumps)
    for lib in (
        "httpx",
        "httpcore",
        "hpack",
        "h2",
        "hyperframe",
        "supabase",
        "celery.utils.functional",
    ):
        logging.getLogger(lib).setLevel(logging.WARNING)
