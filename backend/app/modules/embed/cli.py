"""Admin CLI for company-tier grants (same service the /api/admin endpoints use).

Run inside the backend container so it uses the app's DB settings:

    docker compose exec backend python -m app.modules.embed.cli \\
        --email ops@example.com --months 3 --domain example.com --domain "*.example.com" --label "Example Tours"

    docker compose exec backend python -m app.modules.embed.cli --revoke 7

The raw embed key is printed once; only its hash is stored, so it cannot be recovered later.
"""

import argparse
import asyncio
import sys

from app.core.config import settings
from app.core.db import async_session_factory, dispose_engine
from app.modules.embed import service


async def _run(args: argparse.Namespace) -> int:
    try:
        async with async_session_factory() as session:
            if args.revoke is not None:
                if not await service.revoke_key(session, args.revoke):
                    print(f"No embed key with id {args.revoke}", file=sys.stderr)
                    return 1
                print(f"Revoked embed key {args.revoke}")
                return 0

            grant = await service.grant_company(session, args.email, args.months, args.domain, args.label)
            print(f"account_id={grant.account.id} entitlement_id={grant.entitlement.id} embed_key_id={grant.embed_key.id}")
            print(f"allowed_domains={', '.join(grant.embed_key.allowed_domains)}")
            print(f"expires_at={grant.entitlement.expires_at.isoformat()}")
            print(f"embed_key={grant.raw_key}   (shown once)")
            for widget in service.WIDGET_SIZES:
                print(f"\nSnippet ({widget} widget):")
                print(service.embed_snippet(grant.raw_key, settings.BACKEND_PUBLIC_URL, widget))
            return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    finally:
        await dispose_engine()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--revoke", type=int, metavar="KEY_ID", help="revoke an existing embed key instead of granting")
    parser.add_argument("--email")
    parser.add_argument("--months", type=int)
    parser.add_argument("--domain", action="append", default=[], help="allowed embedding domain (repeatable)")
    parser.add_argument("--label")
    args = parser.parse_args()
    if args.revoke is None and not (args.email and args.months and args.domain):
        parser.error("--email, --months and at least one --domain are required to grant")
    sys.exit(asyncio.run(_run(args)))


if __name__ == "__main__":
    main()
