"""The entry point of the service and nothing else: the real main, the app and the way to serve it, are in `composition_root/main.py`.

    python main.py                          serves the app on HTTP_ADDR (default :7998)
    uvicorn main:app                        the same app, for a server that wants an import string
"""
from composition_root.main import app, run

__all__ = [
    "app",
    "run",
]

if __name__ == "__main__":
    run()
