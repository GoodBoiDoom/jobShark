#!/usr/bin/env python3
"""Main discovery pipeline entry point."""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from job_shark.agents.discovery.discovery_agent import run_discovery
from job_shark.config.settings import get_settings


async def main():
    settings = get_settings()

    # Check for API key
    if not settings.tavily_api_key:
        print("❌ TAVILY_API_KEY not set in .env")
        print("   Create .env with: TAVILY_API_KEY=your_key_here")
        sys.exit(1)

    print("🚀 JobShark Discovery Pipeline")
    print("=" * 40)
    print(f"Context vault: {settings.context_vault_path}")
    print(f"Opportunities vault: {settings.opportunities_vault_path}")
    print(f"Database: {settings.database_url}")
    print()

    try:
        result = await run_discovery()

        print("\n" + "=" * 40)
        print("📊 FINAL SUMMARY")
        print("=" * 40)
        for k, v in result["metrics"].items():
            print(f"  {k}: {v}")

        if result["errors"]:
            print(f"\n⚠️  Errors ({len(result['errors'])}):")
            for err in result["errors"]:
                print(f"  - {err}")

        print(f"\n📁 Results written to:")
        print(f"  - {settings.opportunities_vault_path}/Opportunities/")
        print(f"  - {settings.context_vault_path}/runs/")

    except KeyboardInterrupt:
        print("\n⏹️  Interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())