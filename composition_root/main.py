import os
import sys

# Run as a script (`python composition_root\\main.py`) the project is not on the path yet: put it there and read `.env` before anything of the service is imported.
sys.path.insert(
    0,
    os.path.abspath(os.path.join(
        os.path.dirname(__file__),
        "..",
    )),
)
from composition_root.paths import ProjectPaths  # noqa: E402

PATHS = ProjectPaths().install()

import uvicorn  # noqa: E402

from composition_root.create_app import create_app  # noqa: E402
from client_connection.infrastructure.inbound.http.http_address import HttpAddress  # noqa: E402

app = create_app(PATHS.root)

if __name__ == "__main__":
    # HTTP_ADDR is `host:port` or `:port` (the name and the format of dynamics_microservice; the deploy sets it)
    address = HttpAddress.parse(os.environ.get("HTTP_ADDR", ""))
    uvicorn.run(
        "composition_root.main:app",
        host=address.host,
        port=address.port,
        reload=os.environ.get("AI_AGENT_RELOAD", "1") == "1",
        log_config=None,
    )
