"""Allow ``python -m automation_research_toolkit`` invocation."""

from .cli import main


if __name__ == "__main__":
    raise SystemExit(main())

