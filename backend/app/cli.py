"""Maintenance commands. Usage: python -m app.cli reset-demo --yes"""

import argparse

from app.config import get_settings
from app.database import Database
from app.services import bootstrap


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    reset = commands.add_parser(
        "reset-demo", help="Delete ALL data and recreate the demo data, dated relative to today"
    )
    reset.add_argument("--yes", action="store_true", help="Confirm that all data will be deleted")
    args = parser.parse_args(argv)

    settings = get_settings()
    if not args.yes:
        parser.error(f"this deletes all data in {settings.database_path}; add --yes to confirm")
    if not settings.seed_demo_data:
        parser.error("SEED_DEMO_DATA is false, so there would be no data to recreate")
    database = Database(settings.database_path)
    bootstrap.reset_demo(database, settings)
    database.dispose()
    print("Demo data recreated.")


if __name__ == "__main__":
    main()
