"""Start Juggle: `python3 -m juggle` runs the local server and opens the browser."""

import argparse
import logging
import threading
import webbrowser

from . import __version__
from .db import default_db_path
from .server import create_server


def main(argv=None):
    parser = argparse.ArgumentParser(prog="juggle", description="Juggle freelancer planner")
    parser.add_argument("--host", default="127.0.0.1", help="interface to bind (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="port (default 8765)")
    parser.add_argument("--db", default=None, help="database file (default ~/.local/share/juggle/juggle.db)")
    parser.add_argument("--no-browser", action="store_true", help="don't open a browser window")
    parser.add_argument("--verbose", action="store_true", help="log every request")
    parser.add_argument("--version", action="version", version="juggle " + __version__)
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    db_path = args.db or default_db_path()
    server = create_server(db_path, host=args.host, port=args.port)
    url = "http://%s:%d/" % (args.host, server.server_address[1])
    print("Juggle %s running at %s (database: %s)" % (__version__, url, db_path))
    print("Press Ctrl+C to stop.")
    if not args.no_browser:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Juggle.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
