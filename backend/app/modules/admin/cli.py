"""Manage admin UI users. Run inside the backend container:

    docker compose exec backend python -m app.modules.admin.cli create-user alice
    docker compose exec backend python -m app.modules.admin.cli set-password alice
    docker compose exec backend python -m app.modules.admin.cli disable alice     # or: enable
    docker compose exec backend python -m app.modules.admin.cli list

Passwords are read from a hidden prompt (never a command-line argument, which would land in shell
history and process listings). There is deliberately no web signup for admins.
"""

import argparse
import asyncio
import getpass
import sys

from app.core.db import async_session_factory, dispose_engine
from app.modules.admin import users


def _prompt_new_password() -> str:
    first = getpass.getpass("New password: ")
    if first != getpass.getpass("Repeat password: "):
        raise ValueError("passwords do not match")
    return first


async def _run(args: argparse.Namespace) -> int:
    try:
        async with async_session_factory() as session:
            if args.command == "create-user":
                user = await users.create_admin_user(session, args.username, _prompt_new_password())
                print(f"Created admin user {user.username!r}. Enable the UI with ADMIN_UI_ENABLED=true, then open /admin/login.")
            elif args.command == "set-password":
                if not await users.set_password(session, args.username, _prompt_new_password()):
                    print(f"No admin user {args.username!r}", file=sys.stderr)
                    return 1
                print("Password updated (existing sessions stay valid until they expire; disable the user to cut them off).")
            elif args.command in ("disable", "enable"):
                if not await users.set_disabled(session, args.username, args.command == "disable"):
                    print(f"No admin user {args.username!r}", file=sys.stderr)
                    return 1
                print(f"{args.command.capitalize()}d {args.username!r}")
            elif args.command == "list":
                for u in await users.list_users(session):
                    print(f"{u.id}\t{u.username}\t{'DISABLED' if u.disabled_at else 'active'}")
        return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    finally:
        await dispose_engine()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("create-user", "set-password", "disable", "enable"):
        sub.add_parser(name).add_argument("username")
    sub.add_parser("list")
    sys.exit(asyncio.run(_run(parser.parse_args())))


if __name__ == "__main__":
    main()
