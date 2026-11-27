"""Frozen desktop entry point. Double-click opens the notebook."""
import sys
from dragonhydra.cli import main

if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:] or ["dashboard"]))

