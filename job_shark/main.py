#!/usr/bin/env python3
"""JobShark CLI entry point."""

import sys
import asyncio


def main():
    if len(sys.argv) < 2:
        print("JobShark - AI-powered internship discovery & application agent")
        print()
        print("Usage:")
        print("  python -m job_shark <command>")
        print()
        print("Commands:")
        print("  init-vaults     Initialize Obsidian vaults and database")
        print("  discover        Run discovery pipeline (search → verify → score → store)")
        print("  help            Show this help")
        return

    command = sys.argv[1]

    if command == "init-vaults":
        from job_shark.scripts.init_vaults import main as init_main
        init_main()

    elif command == "discover":
        from job_shark.scripts.run_discovery import main as discover_main
        asyncio.run(discover_main())

    elif command == "help":
        print("JobShark - AI-powered internship discovery & application agent")
        print()
        print("Usage:")
        print("  python -m job_shark <command>")
        print()
        print("Commands:")
        print("  init-vaults     Initialize Obsidian vaults and database")
        print("  discover        Run discovery pipeline (search → verify → score → store)")
        print("  help            Show this help")

    else:
        print(f"Unknown command: {command}")
        print("Run 'python -m job_shark help' for usage")
        sys.exit(1)


if __name__ == "__main__":
    main()