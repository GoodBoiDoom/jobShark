#!/usr/bin/env python3
"""Initialize both Obsidian vaults with proper structure and starter files."""

import datetime
from pathlib import Path
from job_shark.config.settings import get_settings
from job_shark.integrations.obsidian.context_vault import ensure_context_vault
from job_shark.integrations.obsidian.opportunities_vault import ensure_opportunities_vault

settings = get_settings()


def main():
    print("🔧 Initializing JobShark vaults...")
    print(f"   Context vault: {settings.context_vault_path}")
    print(f"   Opportunities vault: {settings.opportunities_vault_path}")

    # Initialize both vaults
    ensure_context_vault()
    print("✅ Context vault initialized")

    ensure_opportunities_vault()
    print("✅ Opportunities vault initialized")

    # Initialize database
    from job_shark.database.repository import init_db
    init_db()
    print("✅ Database initialized")

    print("\n🎉 All vaults and database ready!")
    print(f"\nNext steps:")
    print(f"  1. Add TAVILY_API_KEY to .env")
    print(f"  2. Run: python -m job_shark discover")
    print(f"  3. Open both vaults in Obsidian")


if __name__ == "__main__":
    main()