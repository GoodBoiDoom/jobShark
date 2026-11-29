"""Playwright-based job page verification."""

import asyncio
import logging
import re
from datetime import datetime
from typing import Optional
from urllib.parse import urljoin, urlparse
from playwright.async_api import async_playwright, Browser, Page, TimeoutError as PlaywrightTimeoutError
from job_shark.config.settings import get_settings
from job_shark.models.opportunity import RawSearchResult, VerifiedOpportunity

logger = logging.getLogger(__name__)

# Domains that consistently block or are job aggregators (not direct company pages)
BLOCKED_DOMAINS = {
    "indeed.com", "linkedin.com", "glassdoor.com", "ziprecruiter.com",
    "simplyhired.com", "monster.com", "careerbuilder.com", "dice.com",
    "reddit.com", "facebook.com", "instagram.com", "youtube.com",
    "twitter.com", "x.com", "arc.dev", "startup.jobs", "remote3.co",
    "jobleads.com", "builtin.com", "simplify.jobs", "tech-internships.eu",
    "jobortunity.ai", "web3.career", "reportix.com", "wbscodingschool.com",
    "pmaccelerator.io", "extern.com", "coursera.org", "prosple.com",
    "fastweb.com", "internshipp.com", "nvidia.wd5.myworkdayjobs.com",
    "jobs.experian.com", "jobs.georgiafintechacademy.org", "careers.ta.com",
    "jobs.g2vp.com", "jobs.thembafund.com", "careers.gorinsystems.com",
}


def _is_blocked_domain(url: str) -> bool:
    """Check if URL is from a known-blocked domain."""
    domain = urlparse(url).netloc.lower().replace("www.", "")
    return any(blocked in domain for blocked in BLOCKED_DOMAINS)


class JobPageVerifier:
    """Verifies job listings by visiting the original page."""

    def __init__(self):
        self.settings = get_settings()
        self.browser: Optional[Browser] = None

    async def __aenter__(self):
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.browser:
            await self.browser.close()
        await self.playwright.stop()

    async def verify(self, raw_result: RawSearchResult) -> Optional[VerifiedOpportunity]:
        """Visit the job page and extract structured information."""
        if not self.browser:
            raise RuntimeError("Verifier not initialized. Use async context manager.")

        url = str(raw_result.url)
        
        # Skip known blocked domains early
        if _is_blocked_domain(url):
            logger.debug(f"Skipping blocked domain: {url}")
            return None
            
        logger.info(f"Verifying: {url}")

        page = await self.browser.new_page()
        page.set_default_timeout(self.settings.verification_timeout_seconds * 1000)

        try:
            await page.goto(url, wait_until="networkidle", timeout=self.settings.verification_timeout_seconds * 1000)

            if await self._is_blocked(page):
                logger.warning(f"Page appears blocked (CAPTCHA/login): {url}")
                return None

            opportunity = await self._extract_job_data(page, url, raw_result.query)
            opportunity.verification_notes = f"Verified via Playwright at {datetime.utcnow().isoformat()}"
            logger.info(f"✓ Verified: {opportunity.title} @ {opportunity.company}")
            return opportunity

        except PlaywrightTimeoutError:
            logger.warning(f"Timeout verifying {url}")
            return None
        except Exception as e:
            logger.error(f"Error verifying {url}: {e}")
            return None
        finally:
            await page.close()

    async def _is_blocked(self, page: Page) -> bool:
        content = await page.content()
        blocked_indicators = [
            "captcha", "cloudflare", "access denied", "blocked",
            "please verify you are human", "checking your browser",
            "enable javascript", "turnstile",
        ]
        content_lower = content.lower()
        return any(indicator in content_lower for indicator in blocked_indicators)

    async def _extract_job_data(self, page: Page, url: str, source_query: str) -> VerifiedOpportunity:
        full_text = await page.inner_text("body")
        json_ld = await self._extract_json_ld(page)

        title = await self._extract_title(page, json_ld)
        company = await self._extract_company(page, json_ld, url)
        location, work_mode = await self._extract_location(page, json_ld, full_text)
        description = await self._extract_description(page, json_ld)
        requirements = await self._extract_requirements(page, full_text)
        responsibilities = await self._extract_responsibilities(page, full_text)
        benefits = await self._extract_benefits(page, full_text)
        deadline = await self._extract_deadline(page, full_text)
        posted_date = await self._extract_posted_date(page, json_ld, full_text)
        apply_url = await self._extract_apply_url(page, url)
        is_open = await self._check_if_open(page, full_text)

        return VerifiedOpportunity(
            title=title or "Unknown Title",
            company=company or "Unknown Company",
            location=location or "Unknown Location",
            work_mode=work_mode,
            url=url,
            apply_url=apply_url,
            description=description,
            requirements=requirements,
            responsibilities=responsibilities,
            benefits=benefits,
            deadline=deadline,
            posted_date=posted_date,
            is_open=is_open,
            source_query=source_query,
        )

    async def _extract_json_ld(self, page: Page) -> list[dict]:
        try:
            scripts = await page.locator('script[type="application/ld+json"]').all()
            data = []
            for script in scripts:
                content = await script.inner_text()
                import json
                try:
                    parsed = json.loads(content)
                    if isinstance(parsed, list):
                        data.extend(parsed)
                    else:
                        data.append(parsed)
                except json.JSONDecodeError:
                    pass
            return data
        except Exception:
            return []

    async def _extract_title(self, page: Page, json_ld: list[dict]) -> Optional[str]:
        for item in json_ld:
            if item.get("@type") == "JobPosting" and item.get("title"):
                return item["title"]

        selectors = [
            "h1[data-testid='job-title']",
            "h1.job-title",
            "h1[class*='title']",
            ".job-header h1",
            "h1",
        ]
        for sel in selectors:
            try:
                el = page.locator(sel).first
                if await el.count() > 0:
                    text = await el.inner_text()
                    if text.strip():
                        return text.strip()
            except Exception:
                pass
        return None

    async def _extract_company(self, page: Page, json_ld: list[dict], url: str) -> Optional[str]:
        for item in json_ld:
            if item.get("@type") == "JobPosting":
                hiring_org = item.get("hiringOrganization")
                if isinstance(hiring_org, dict) and hiring_org.get("name"):
                    return hiring_org["name"]
                elif isinstance(hiring_org, str):
                    return hiring_org

        selectors = [
            "[data-testid='company-name']",
            ".company-name",
            "[class*='company'] a",
            "meta[property='og:site_name']",
        ]
        for sel in selectors:
            try:
                el = page.locator(sel).first
                if await el.count() > 0:
                    text = await el.inner_text()
                    if text.strip():
                        return text.strip()
            except Exception:
                pass

        domain = urlparse(url).netloc.replace("www.", "")
        return domain.split(".")[0].title()

    async def _extract_location(self, page: Page, json_ld: list[dict], full_text: str) -> tuple[str, str]:
        location = "Unknown"
        work_mode = "unknown"

        for item in json_ld:
            if item.get("@type") == "JobPosting":
                job_loc = item.get("jobLocation")
                if job_loc:
                    if isinstance(job_loc, list) and job_loc:
                        job_loc = job_loc[0]
                    if isinstance(job_loc, dict):
                        addr = job_loc.get("address", {})
                        if isinstance(addr, dict):
                            parts = []
                            for key in ["addressLocality", "addressRegion", "addressCountry"]:
                                if addr.get(key):
                                    parts.append(addr[key])
                            location = ", ".join(parts) if parts else location
                    elif isinstance(job_loc, str):
                        location = job_loc

        remote_keywords = ["remote", "work from home", "wfh", "distributed", "anywhere", "worldwide"]
        text_lower = full_text.lower()
        if any(kw in text_lower for kw in remote_keywords):
            work_mode = "remote"
            if location == "Unknown":
                location = "Remote"

        return location, work_mode

    async def _extract_description(self, page: Page, json_ld: list[dict]) -> str:
        for item in json_ld:
            if item.get("@type") == "JobPosting" and item.get("description"):
                return item["description"][:5000]

        selectors = [
            "[data-testid='job-description']",
            ".job-description",
            "[class*='description']",
            "section:has(h2:has-text('Description'))",
        ]
        for sel in selectors:
            try:
                el = page.locator(sel).first
                if await el.count() > 0:
                    text = await el.inner_text()
                    if text.strip():
                        return text.strip()[:5000]
            except Exception:
                pass
        return ""

    async def _extract_requirements(self, page: Page, full_text: str) -> list[str]:
        requirements = []
        section_keywords = ["requirements", "qualifications", "what you need", "must have", "required"]
        text_lower = full_text.lower()

        for keyword in section_keywords:
            idx = text_lower.find(keyword)
            if idx != -1:
                section = full_text[idx:idx + 2000]
                bullets = re.split(r"[\n•\-\*]", section)
                for bullet in bullets:
                    bullet = bullet.strip()
                    if len(bullet) > 20 and len(bullet) < 500:
                        requirements.append(bullet)
                break

        return requirements[:20]

    async def _extract_responsibilities(self, page: Page, full_text: str) -> list[str]:
        responsibilities = []
        section_keywords = ["responsibilities", "what you'll do", "duties", "role", "day to day"]
        text_lower = full_text.lower()

        for keyword in section_keywords:
            idx = text_lower.find(keyword)
            if idx != -1:
                section = full_text[idx:idx + 2000]
                bullets = re.split(r"[\n•\-\*]", section)
                for bullet in bullets:
                    bullet = bullet.strip()
                    if len(bullet) > 20 and len(bullet) < 500:
                        responsibilities.append(bullet)
                break

        return responsibilities[:20]

    async def _extract_benefits(self, page: Page, full_text: str) -> list[str]:
        benefits = []
        section_keywords = ["benefits", "perks", "what we offer", "compensation", "package"]
        text_lower = full_text.lower()

        for keyword in section_keywords:
            idx = text_lower.find(keyword)
            if idx != -1:
                section = full_text[idx:idx + 2000]
                bullets = re.split(r"[\n•\-\*]", section)
                for bullet in bullets:
                    bullet = bullet.strip()
                    if len(bullet) > 10 and len(bullet) < 500:
                        benefits.append(bullet)
                break

        return benefits[:15]

    async def _extract_deadline(self, page: Page, full_text: str) -> Optional[datetime]:
        date_patterns = [
            r"(?:deadline|apply by|closes|closing date)[:\s]*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
            r"(?:deadline|apply by|closes|closing date)[:\s]*([A-Za-z]+ \d{1,2},? \d{4})",
        ]
        text_lower = full_text.lower()
        for pattern in date_patterns:
            match = re.search(pattern, text_lower)
            if match:
                date_str = match.group(1)
                for fmt in ["%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%m/%d/%Y", "%B %d, %Y", "%b %d, %Y"]:
                    try:
                        return datetime.strptime(date_str, fmt)
                    except ValueError:
                        continue
        return None

    async def _extract_posted_date(self, page: Page, json_ld: list[dict], full_text: str) -> Optional[datetime]:
        for item in json_ld:
            if item.get("@type") == "JobPosting" and item.get("datePosted"):
                try:
                    return datetime.fromisoformat(item["datePosted"].replace("Z", "+00:00"))
                except Exception:
                    pass
        return None

    async def _extract_apply_url(self, page: Page, base_url: str) -> Optional[str]:
        selectors = [
            "a[data-testid='apply-button']",
            "a[href*='apply']",
            "button:has-text('Apply')",
            "a:has-text('Apply')",
            "a:has-text('Apply now')",
        ]
        for sel in selectors:
            try:
                el = page.locator(sel).first
                if await el.count() > 0:
                    href = await el.get_attribute("href")
                    if href:
                        return urljoin(base_url, href)
            except Exception:
                pass
        return None

    async def _check_if_open(self, page: Page, full_text: str) -> bool:
        closed_indicators = [
            "position filled", "no longer accepting", "closed", "expired",
            "this job is no longer available", "role has been filled", "applications closed",
        ]
        text_lower = full_text.lower()
        return not any(indicator in text_lower for indicator in closed_indicators)


async def verify_opportunities(raw_results: list[RawSearchResult]) -> list[VerifiedOpportunity]:
    settings = get_settings()
    semaphore = asyncio.Semaphore(settings.max_concurrent_verifications)

    async def verify_one(result: RawSearchResult) -> Optional[VerifiedOpportunity]:
        async with semaphore:
            async with JobPageVerifier() as verifier:
                return await verifier.verify(result)

    tasks = [verify_one(r) for r in raw_results]
    results = await asyncio.gather(*tasks)
    return [r for r in results if r is not None]