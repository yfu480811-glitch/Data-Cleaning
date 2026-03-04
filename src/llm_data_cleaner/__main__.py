"""Module entrypoint for ``python -m llm_data_cleaner``."""

from .cli import build_parser, run_from_args


def main() -> int:
    """Parse arguments and dispatch CLI execution."""
    parser = build_parser()
    args = parser.parse_args()
    return run_from_args(args)


if __name__ == "__main__":
    raise SystemExit(main())
