import logging

# The libraries under the MCP client log the address of the server (httpx, httpcore) and, at DEBUG, the whole message sent, which holds the arguments of a
# tool call (mcp). Keep them quiet whatever LOG_LEVEL says: no URL, no argument and no answer may reach a log.
CHATTY_LIBRARIES = ("httpx", "httpcore", "mcp.client")


def quiet_client_libraries() -> None:
    for name in CHATTY_LIBRARIES:
        logging.getLogger(name).setLevel(logging.WARNING)
