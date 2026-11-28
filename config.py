"""Configuration for the ThomasNet Scraper. Everything can be set with an environment
variable; the defaults work out of the box.

    PORT              port the API listens on (default 8000)
    THOMASNET_PROXY   proxy URL for every request, e.g. http://user:pass@host:port
                      (default: none, requests go out from your own connection).
                      The scraper reads ThomasNet's public data API over
                      plain HTTP, and your own connection is all it needs.
                      Set a proxy only if your IP gets blocked.

Everything else below is a plain constant with a working default.
"""
import os

PORT = int(os.environ.get("PORT", "8000"))

THOMASNET_PROXY = os.environ.get("THOMASNET_PROXY") or None


# ---- what the code reads off config: defaults for a direct run ----
MAX_RETRIES = 3
RETRY_BACKOFF = 2
THOMASNET_EXIT = THOMASNET_PROXY      # the exit every session leaves through: your proxy, or direct
