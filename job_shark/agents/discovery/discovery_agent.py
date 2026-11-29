"""Discovery agent - orchestrates search, verification, evaluation, and storage."""

import uuid
from datetime import datetime
from typing import Optional
from job_shark.config.settings import get_settings
from job_shark.integrations.search.tavily_client import TavilySearchClient, generate_search_queries
from job_shark.integrations.browser.verifier import verify_opportunities
from job_shark.agents.evaluation.evaluator import evaluate_opportunities
from job_shark.integrations.obsidian.opportunities_vault import (
    write_opportunity,
    update_dashboard,
    write_run_report,
    ensure_opportunities_vault,
)
from job_shark.integrations.obsidian.context_vault import log_run
from job_shark.models.opportunity import RawSearchResult, ScoredOpportunity, OpportunityStatus

settings = get_settings()


class DiscoveryAgent:
    """Main discovery pipeline orchestrator."""

    def __init__(self):
        self.search_client = TavilySearchClient()
        self.run_id = str(uuid.uuid4())[:8]

    async def run(self) -> dict:
        """Execute the full discovery pipeline."""
        start_time = datetime.utcnow()
        errors = []
        metrics = {}

        # Ensure vaults exist
        ensure_opportunities_vault()

        # Phase 1: Search
        print("🔍 Phase 1: Searching for opportunities...")
        queries = generate_search_queries()
        raw_results = await self.search_client.search_multiple(queries)
        metrics["raw_results"] = len(raw_results)
        print(f"   Found {len(raw_results)} unique raw results")

        if not raw_results:
            errors.append("No search results returned")
            return self._finalize(metrics, errors, start_time)

        # Phase 2: Verify
        print("✅ Phase 2: Verifying opportunities...")
        verified = await verify_opportunities(raw_results)
        metrics["verified"] = len(verified)
        print(f"   Successfully verified {len(verified)} opportunities")

        if not verified:
            errors.append("No opportunities passed verification")
            return self._finalize(metrics, errors, start_time)

        # Phase 3: Evaluate & Score
        print("📊 Phase 3: Scoring opportunities...")
        scored = evaluate_opportunities(verified)
        metrics["scored"] = len(scored)

        # Count by status
        shortlisted = [s for s in scored if s.status == OpportunityStatus.SHORTLISTED]
        eligible = [s for s in scored if s.status == OpportunityStatus.ELIGIBLE]
        discovered = [s for s in scored if s.status == OpportunityStatus.DISCOVERED]
        ineligible = [s for s in scored if s.status == OpportunityStatus.INELIGIBLE]

        metrics["shortlisted"] = len(shortlisted)
        metrics["eligible"] = len(eligible)
        metrics["discovered"] = len(discovered)
        metrics["ineligible"] = len(ineligible)
        print(f"   Shortlisted: {len(shortlisted)}, Eligible: {len(eligible)}, Discovered: {len(discovered)}, Ineligible: {len(ineligible)}")

        # Phase 4: Deduplicate
        print("🔄 Phase 4: Deduplicating...")
        unique = self._deduplicate(scored)
        metrics["after_dedup"] = len(unique)
        print(f"   {len(scored) - len(unique)} duplicates removed")

        # Phase 5: Write to Obsidian
        print("📝 Phase 5: Writing to Obsidian vault...")
        for opp in unique:
            try:
                write_opportunity(opp)
            except Exception as e:
                errors.append(f"Failed to write {opp.title} @ {opp.company}: {e}")

        # Update dashboard
        update_dashboard(
            discovered_count=len(discovered) + len(eligible),
            shortlisted_count=len(shortlisted),
            run_summary=f"- **Run {self.run_id}** ({start_time.strftime('%H:%M')}): {len(unique)} opportunities processed, {len(shortlisted)} shortlisted",
        )

        # Write run report
        write_run_report(self.run_id, metrics, unique, errors)

        # Log to context vault
        log_run(self.run_id, "discovery", metrics, errors)

        return self._finalize(metrics, errors, start_time)

    def _deduplicate(self, opportunities: list[ScoredOpportunity]) -> list[ScoredOpportunity]:
        """Remove duplicates based on company + role + URL similarity."""
        seen = set()
        unique = []

        for opp in opportunities:
            # Normalize company name
            company_norm = opp.company.lower().strip()
            company_norm = company_norm.replace("inc.", "").replace("inc", "").replace("gmbh", "").replace("ltd", "").strip()
            company_norm = company_norm.replace(".", "").replace(",", "")

            # Normalize role
            role_norm = opp.title.lower().strip()
            role_norm = role_norm.replace("intern", "").replace("internship", "").replace("junior", "").strip()

            # Create dedup key
            key = f"{company_norm}|{role_norm}"

            if key not in seen:
                seen.add(key)
                unique.append(opp)
            else:
                # Keep the higher-scored one
                for i, existing in enumerate(unique):
                    existing_key = f"{existing.company.lower().strip()}|{existing.title.lower().strip()}"
                    if existing_key == key and opp.match_score > existing.match_score:
                        unique[i] = opp
                        break

        return unique

    def _finalize(self, metrics: dict, errors: list, start_time: datetime) -> dict:
        duration = (datetime.utcnow() - start_time).total_seconds()
        metrics["duration_seconds"] = round(duration, 1)
        metrics["run_id"] = self.run_id
        metrics["errors"] = len(errors)

        print(f"\n✅ Discovery complete in {duration:.1f}s")
        print(f"   Run ID: {self.run_id}")
        for k, v in metrics.items():
            print(f"   {k}: {v}")

        if errors:
            print(f"   Errors: {len(errors)}")
            for err in errors:
                print(f"     - {err}")

        return {
            "run_id": self.run_id,
            "metrics": metrics,
            "errors": errors,
        }


async def run_discovery() -> dict:
    """Entry point for discovery pipeline."""
    agent = DiscoveryAgent()
    return await agent.run()