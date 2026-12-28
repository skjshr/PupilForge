"""Run from a trusted checkout without installing the package."""
from pupilforge.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
