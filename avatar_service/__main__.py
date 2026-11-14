import logging
import os

import uvicorn

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
uvicorn.run(
    "avatar_service.server:app",
    host=os.environ.get("AVATAR_HOST", "127.0.0.1"),
    port=int(os.environ.get("AVATAR_PORT", "8890")),
    log_level="info",
)
