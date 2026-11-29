"""Opportunity evaluation and scoring."""

import re
from datetime import datetime, timedelta
from typing import Optional
from job_shark.config.settings import get_settings, get_candidate_skills_flat
from job_shark.models.opportunity import VerifiedOpportunity, ScoredOpportunity, OpportunityStatus

settings = get_settings()
CANDIDATE_SKILLS = get_candidate_skills_flat()
SHORTLIST_THRESHOLD = settings.shortlist_threshold


class OpportunityEvaluator:
    """Scores and evaluates opportunities against candidate profile."""

    def __init__(self):
        self.candidate_skills = [s.lower() for s in CANDIDATE_SKILLS]
        self.candidate_roles = [
            "software engineering",
            "backend developer",
            "full stack developer",
            "python developer",
        ]
        self.candidate_locations = [
            "remote",
            "germany",
            "netherlands",
            "united kingdom",
            "europe",
        ]
        self.candidate_domains = [
            "saas",
            "fintech",
            "ai",
            "ml",
            "machine learning",
            "developer tools",
            "cloud",
        ]

    def evaluate(self, opp: VerifiedOpportunity) -> ScoredOpportunity:
        """Evaluate a verified opportunity and return scored version."""
        # Hard eligibility filters first
        if not self._check_eligibility(opp):
            return self._create_scored(opp, 0, OpportunityStatus.INELIGIBLE, "Failed hard eligibility filters")

        # Calculate weighted scores
        skill_score = self._score_skills(opp)
        role_score = self._score_role(opp)
        location_score = self._score_location(opp)
        domain_score = self._score_domain(opp)
        recency_score = self._score_recency(opp)
        eligibility_score = 100  # Passed hard filters

        # Weighted total
        weights = {
            "skill_match": 0.30,
            "role_relevance": 0.20,
            "location_preference": 0.15,
            "domain_match": 0.15,
            "recency": 0.10,
            "eligibility": 0.10,
        }

        total_score = int(
            skill_score * weights["skill_match"]
            + role_score * weights["role_relevance"]
            + location_score * weights["location_preference"]
            + domain_score * weights["domain_match"]
            + recency_score * weights["recency"]
            + eligibility_score * weights["eligibility"]
        )

        # Determine status
        if total_score >= SHORTLIST_THRESHOLD:
            status = OpportunityStatus.SHORTLISTED
        elif total_score >= 50:
            status = OpportunityStatus.ELIGIBLE
        else:
            status = OpportunityStatus.DISCOVERED

        # Build analysis
        analysis = self._build_analysis(opp, skill_score, role_score, location_score, domain_score)
        missing = self._identify_missing_requirements(opp)

        return ScoredOpportunity(
            **opp.model_dump(),
            match_score=total_score,
            score_breakdown={
                "Technical Skill Match": skill_score,
                "Role Relevance": role_score,
                "Location Preference": location_score,
                "Domain Match": domain_score,
                "Recency": recency_score,
                "Eligibility": eligibility_score,
            },
            match_analysis=analysis,
            missing_requirements=missing,
            status=status,
        )

    def _check_eligibility(self, opp: VerifiedOpportunity) -> bool:
        """Hard eligibility filters - must pass all."""
        # Must be open
        if not opp.is_open:
            return False

        # Check for visa sponsorship requirements (if candidate needs it)
        text = (opp.description + " " + " ".join(opp.requirements)).lower()
        if "visa sponsorship not provided" in text or "no visa sponsorship" in text:
            pass

        # Check for degree requirements
        degree_keywords = ["phd required", "ph.d. required", "doctorate required", "master's degree required", "masters required"]
        if any(kw in text for kw in degree_keywords):
            pass

        return True

    def _score_skills(self, opp: VerifiedOpportunity) -> int:
        """Score technical skill match (0-100)."""
        text = (opp.description + " " + " ".join(opp.requirements) + " " + " ".join(opp.responsibilities)).lower()

        if not self.candidate_skills:
            return 50

        matches = 0
        for skill in self.candidate_skills:
            pattern = r"\b" + re.escape(skill.lower()) + r"\b"
            if re.search(pattern, text):
                matches += 1

        pct = matches / len(self.candidate_skills)
        return min(int(pct * 100), 100)

    def _score_role(self, opp: VerifiedOpportunity) -> int:
        """Score role relevance (0-100)."""
        title_lower = opp.title.lower()

        for role in self.candidate_roles:
            if role in title_lower:
                return 100

        if "engineer" in title_lower or "developer" in title_lower:
            if "intern" in title_lower or "junior" in title_lower or "graduate" in title_lower:
                return 75
            return 50

        if "intern" in title_lower:
            return 60

        return 30

    def _score_location(self, opp: VerifiedOpportunity) -> int:
        """Score location preference (0-100)."""
        location_lower = opp.location.lower()
        work_mode_lower = opp.work_mode.lower()

        if "remote" in work_mode_lower or "remote" in location_lower:
            return 100

        for loc in self.candidate_locations:
            if loc in location_lower:
                return 90

        if "europe" in location_lower or "eu" in location_lower:
            return 70

        if "hybrid" in work_mode_lower:
            return 60

        return 30

    def _score_domain(self, opp: VerifiedOpportunity) -> int:
        """Score domain/industry match (0-100)."""
        text = (opp.description + " " + opp.company).lower()

        for domain in self.candidate_domains:
            if domain in text:
                return 100

        return 40

    def _score_recency(self, opp: VerifiedOpportunity) -> int:
        """Score based on how recent the posting is (0-100)."""
        if not opp.posted_date:
            return 50

        days_old = (datetime.utcnow() - opp.posted_date).days

        if days_old <= 7:
            return 100
        elif days_old <= 14:
            return 80
        elif days_old <= 30:
            return 60
        elif days_old <= 60:
            return 40
        else:
            return 20

    def _build_analysis(
        self,
        opp: VerifiedOpportunity,
        skill_score: int,
        role_score: int,
        location_score: int,
        domain_score: int,
    ) -> str:
        """Build human-readable match analysis."""
        parts = []

        matched_skills = []
        text = (opp.description + " " + " ".join(opp.requirements)).lower()
        for skill in self.candidate_skills:
            if re.search(r"\b" + re.escape(skill) + r"\b", text):
                matched_skills.append(skill)

        if matched_skills:
            parts.append(f"✅ **Matched skills ({len(matched_skills)}):** {', '.join(matched_skills[:10])}")
        else:
            parts.append("❌ **No candidate skills explicitly mentioned in job posting**")

        if role_score >= 75:
            parts.append(f"✅ **Role match:** Strong alignment with target roles")
        elif role_score >= 50:
            parts.append(f"⚠️ **Role match:** Partial alignment")
        else:
            parts.append(f"❌ **Role match:** Low alignment with target roles")

        if location_score >= 90:
            parts.append(f"✅ **Location:** Matches preferred locations")
        elif location_score >= 60:
            parts.append(f"⚠️ **Location:** Acceptable (hybrid/Europe)")
        else:
            parts.append(f"❌ **Location:** Not in preferred locations")

        if domain_score >= 100:
            parts.append(f"✅ **Domain:** Matches interest areas")
        else:
            parts.append(f"ℹ️ **Domain:** Not explicitly in target domains")

        return "\n\n".join(parts)

    def _identify_missing_requirements(self, opp: VerifiedOpportunity) -> list[str]:
        """Identify requirements the candidate likely doesn't meet."""
        missing = []
        text = (opp.description + " " + " ".join(opp.requirements)).lower()

        checks = {
            "PhD": ["phd", "ph.d.", "doctorate"],
            "Master's degree": ["master's degree", "masters degree", "msc", "m.sc."],
            "5+ years experience": ["5+ years", "five years", "5 years experience"],
            "AWS certification": ["aws certified", "aws certification"],
            "Kubernetes": ["kubernetes", "k8s"],
            "GraphQL": ["graphql"],
            "TypeScript": ["typescript"],
            "Go/Golang": ["golang", "go language"],
            "Java": ["java developer", "java experience"],
            "C++": ["c++", "cpp"],
        }

        for req_name, keywords in checks.items():
            if any(kw in text for kw in keywords):
                has_it = any(kw in " ".join(self.candidate_skills).lower() for kw in keywords)
                if not has_it:
                    missing.append(req_name)

        return missing

    def _create_scored(
        self,
        opp: VerifiedOpportunity,
        score: int,
        status: OpportunityStatus,
        analysis: str,
    ) -> ScoredOpportunity:
        return ScoredOpportunity(
            **opp.model_dump(),
            match_score=score,
            score_breakdown={},
            match_analysis=analysis,
            missing_requirements=[],
            status=status,
        )


def evaluate_opportunities(opportunities: list[VerifiedOpportunity]) -> list[ScoredOpportunity]:
    """Evaluate a list of opportunities."""
    evaluator = OpportunityEvaluator()
    return [evaluator.evaluate(opp) for opp in opportunities]