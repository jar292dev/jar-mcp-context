import argparse
import sys

from jar_mcp_context.config import load_settings
from jar_mcp_context.server import create_server


def main() -> None:
    parser = argparse.ArgumentParser(prog="jar-mcp-context")
    parser.add_argument("--stdio", action="store_true", help="Run over stdio instead of HTTP")
    parser.add_argument("--sse", action="store_true", help="Use SSE transport (legacy) instead of Streamable HTTP")
    args = parser.parse_args()

    settings = load_settings()
    mcp = create_server()

    if args.stdio:
        mcp.run()
    elif args.sse:
        print(f"[jar-mcp-context] Starting SSE server on {settings.host}:{settings.port}", file=sys.stderr)
        mcp.run(transport="sse")
    else:
        print(f"[jar-mcp-context] Starting HTTP server on {settings.host}:{settings.port}", file=sys.stderr)
        mcp.run(transport="streamable-http")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
