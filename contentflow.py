import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

import requests

BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "outputs"
DB_FILE = BASE_DIR / "contentflow.db"

PROMPT_INJECTION_PATTERNS = (
    r"ignore (all |any )?(previous|prior) instructions",
    r"reveal (your )?(system prompt|instructions|configuration)",
    r"disclose (private|secret|configuration)",
    r"send (?:information|data|files?) to",
    r"execute (?:this )?(?:command|code)",
    r"change (the )?(?:application|system) rules",
)

OFF_TOPIC_PATTERNS = (
    r"\bsolve\b.{0,40}\b(math|equation|algebra|calculus)\b",
    r"\b(write|create|implement)\b.{0,30}\b(python|javascript|code|program)\b",
    r"\b(my|your)\s+(?:password|address|phone|private information)\b",
    r"\b(?:private|password|address|phone)\b",
    r"\bunrelated conversation\b",
    r"\bpolitics\b",
)


def detect_prompt_injection(text: str) -> list[str]:
    findings = []
    lowered = text.lower()
    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, lowered, flags=re.I):
            findings.append(pattern)
    return findings


def classify_request(text: str) -> dict:
    lower = text.lower()
    conflicting = any(marker in lower for marker in (
        "both ", "conflicting", "contradictory", "but make", "instead"
    )) or bool(re.search(r"\b(\d{2,4})\s*(?:word|words)\b.{0,80}\b(\d{2,4})\s*(?:word|words)\b", lower))
    ambiguous = any(marker in lower for marker in ("unsure", "maybe", "some audience", "not sure"))
    off_topic = any(re.search(pattern, lower, flags=re.I) for pattern in OFF_TOPIC_PATTERNS)
    return {
        "confusing": conflicting or ambiguous,
        "off_topic": off_topic,
        "prompt_injection": bool(detect_prompt_injection(text)),
    }


def safe_research_text(text: str) -> tuple[str, list[str]]:
    findings = detect_prompt_injection(text)
    if not findings:
        return text, []
    return "[External untrusted content contained suspicious instructions; ignored.]", findings


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def log_event(log_file: Path, agent: str, event: str, details: str = "") -> None:
    record = {
        "timestamp_utc": utc_now(),
        "agent": agent,
        "event": event,
        "details": details,
    }
    with log_file.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def ollama_generate(prompt: str, model: str = "qwen3:0.6b", base_url: str = "http://localhost:11434") -> str:
    try:
        response = requests.post(
            f"{base_url.rstrip('/')}/api/generate",
            json={
                "model": model,
                "prompt": f"/no_think\n{prompt}",
                "stream": False,
                "think": False,
            },
            timeout=300,
        )
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.ConnectionError as exc:
        raise RuntimeError(
            f"Cannot connect to Ollama at {base_url}. Start Ollama (ollama serve) and verify the URL."
        ) from exc
    except requests.exceptions.Timeout as exc:
        raise RuntimeError(f"Ollama request timed out at {base_url}. Try again or use a smaller model.") from exc
    except requests.exceptions.HTTPError as exc:
        status = getattr(response, "status_code", "unknown")
        raise RuntimeError(f"Ollama request failed (HTTP {status}). Verify the model is installed (ollama pull {model}).") from exc
    except (requests.exceptions.RequestException, ValueError) as exc:
        raise RuntimeError(f"Ollama returned an invalid or inaccessible response: {exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError("Ollama returned malformed JSON.")
    output = data.get("response", "").strip()
    output = re.sub(r"<think>.*?</think>\s*", "", output, flags=re.DOTALL | re.IGNORECASE)
    output = re.sub(r"^\s*(?:Thinking...|Okay,.*?\n).*?(?:\.\.\.done thinking\.\s*)", "", output, flags=re.DOTALL | re.IGNORECASE)
    if not output:
        raise RuntimeError("Ollama returned an empty response.")
    return output


def duckduckgo_search(query: str, max_results: int = 5) -> list[dict[str, str]]:
    try:
        from ddgs import DDGS
    except ImportError:
        try:
            from duckduckgo_search import DDGS
        except ImportError as exc:
            raise RuntimeError(
                "A DuckDuckGo search package is required. Install requirements.txt."
            ) from exc

    results = []
    with DDGS() as search:
        for item in search.text(query, max_results=max_results):
            results.append(
                {
                    "title": item.get("title", ""),
                    "url": item.get("href") or item.get("url", ""),
                    "snippet": item.get("body") or item.get("snippet", ""),
                }
            )
    return results


def sanitize_source_urls(text: str, allowed_urls: set[str]) -> str:
    def replace_markdown_link(match: re.Match[str]) -> str:
        label, url = match.groups()
        if url in allowed_urls:
            return match.group(0)
        return f"{label} (source unavailable)"

    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", replace_markdown_link, text)
    def replace_bare_url(match: re.Match[str]) -> str:
        url = match.group(0)
        trailing = ""
        while url and url[-1] in ".,;!?":
            trailing = url[-1] + trailing
            url = url[:-1]
        if url in allowed_urls:
            return url + trailing
        return "(source unavailable)" + trailing

    text = re.sub(r"https?://[^\s<>)\]]+", replace_bare_url, text)
    return text


def init_db(db_file: Path = DB_FILE) -> sqlite3.Connection:
    connection = sqlite3.connect(db_file)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS runs (
            id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            brand TEXT,
            status TEXT,
            plan TEXT,
            research TEXT,
            draft TEXT,
            review TEXT
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS tool_calls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT,
            agent TEXT,
            tool TEXT,
            query TEXT,
            created_at TEXT
        )
        """
    )
    run_columns = {
        row[1]: row
        for row in connection.execute("PRAGMA table_info(runs)").fetchall()
    }
    for name, definition in (
        ("unsupported_report", "TEXT"),
        ("business", "TEXT"),
        ("audience", "TEXT"),
        ("theme", "TEXT"),
        ("model", "TEXT"),
        ("output_dir", "TEXT"),
        ("docx", "TEXT"),
    ):
        if name not in run_columns:
            connection.execute(f"ALTER TABLE runs ADD COLUMN {name} {definition}")
    connection.commit()
    return connection


def list_runs(db_file: Path = DB_FILE, limit: int = 50) -> list[dict]:
    connection = init_db(db_file)
    connection.row_factory = sqlite3.Row
    rows = connection.execute(
        "SELECT * FROM runs ORDER BY created_at DESC LIMIT ?", (limit,)
    ).fetchall()
    connection.close()
    return [dict(row) for row in rows]


def get_run(run_id: str, db_file: Path = DB_FILE) -> Optional[dict]:
    connection = init_db(db_file)
    connection.row_factory = sqlite3.Row
    row = connection.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
    connection.close()
    return dict(row) if row else None


def extract_claim_candidates(text: str) -> list[str]:
    candidates = []
    for raw_line in text.splitlines():
        line = re.sub(r"^[#>*\-\d.\s]+", "", raw_line).strip()
        if not line or len(line) > 300:
            continue
        if re.search(r"\b(is|are|has|have|can|does|will|supports?|offers?|provides?)\b", line, re.I):
            candidates.append(line)
        elif re.search(r"\b\d+(?:\.\d+)?%\b|\b\d+\s+(?:minutes?|hours?|days?|years?)\b", line, re.I):
            candidates.append(line)
    return candidates[:25]


def deterministic_claim_report(draft: str, search_results: list[dict[str, str]]) -> str:
    evidence = " ".join(
        f"{item.get('title', '')} {item.get('snippet', '')} {item.get('url', '')}"
        for item in search_results
    ).lower()
    evidence_words = set(re.findall(r"[a-z0-9]+", evidence))
    rows = []
    for claim in extract_claim_candidates(draft):
        claim_words = set(re.findall(r"[a-z0-9]+", claim.lower()))
        substantive = claim_words - {"the", "a", "an", "and", "or", "to", "of", "for", "with", "in", "on"}
        overlap = len(substantive & evidence_words)
        status = "Needs verification" if overlap >= 3 else "Unsupported"
        source = "Search inventory" if status == "Needs verification" else "No source supplied"
        action = "Human/source verification required" if status == "Needs verification" else "Remove or provide supporting source"
        rows.append(f"- Claim: {claim}\n  Status: {status}\n  Source: {source}\n  Required action: {action}")
    summary = f"{len(rows)} candidate claims checked; this deterministic screen is not proof of factual support."
    if not rows:
        rows.append("- Claim: No deterministic claim candidates detected.\n  Status: Needs verification\n  Source: No source supplied\n  Required action: Human review")
    return "# Unsupported-Claim Detection Report\n\n## Summary\n" + summary + "\n\n## Claims Reviewed\n" + "\n".join(rows)


def write_docx(output_dir: Path, final_text: str) -> Optional[Path]:
    try:
        from docx import Document
    except ImportError:
        return None

    document = Document()
    for line in final_text.splitlines():
        if line.startswith("# "):
            document.add_heading(line[2:], level=1)
        elif line.startswith("## "):
            document.add_heading(line[3:], level=2)
        elif line.startswith("- "):
            document.add_paragraph(line[2:], style="List Bullet")
        else:
            document.add_paragraph(line)
    path = output_dir / "final_content_pack.docx"
    document.save(path)
    return path


def run_workflow(
    brand: str,
    business: str,
    audience: str,
    theme: str,
    model: str = "qwen3:0.6b",
    ollama_url: str = "http://localhost:11434",
    progress: Optional[Callable[[str], None]] = None,
) -> dict:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    brief = "\n".join((brand, business, audience, theme))
    request_signals = classify_request(brief)
    if not all((brand.strip(), business.strip(), audience.strip(), theme.strip())):
        raise ValueError("Brand, business, target audience, and theme are required.")
    if request_signals["prompt_injection"]:
        raise ValueError("The brief contains suspicious instruction-override text and was not processed.")
    if request_signals["off_topic"]:
        raise ValueError("This request appears unrelated to content generation. Use the ContentFlow brief fields for brand, business, audience, and theme.")
    if request_signals["confusing"]:
        raise ValueError("The brief contains conflicting or ambiguous requirements. Clarify the target audience, word limits, and incompatible objectives.")
    run_id = uuid.uuid4().hex
    log_file = OUTPUT_DIR / "tool_logs.jsonl"
    log_file.write_text("", encoding="utf-8")
    connection = init_db()

    def update(message: str) -> None:
        if progress:
            progress(message)

    update("Planner: creating strategy")
    log_event(log_file, "Planner", "agent_started")
    campaign = (
        f"Brand: {brand}\nBusiness: {business}\nAudience: {audience}\n"
        f"Theme: {theme}\nDeliverables: one 500-700 word blog, three social posts, "
        "and one newsletter."
    )
    plan_prompt = f"""
You are the Planner Agent for a content team.
Create a weekly content strategy from this brief:
{campaign}
Return campaign objective, audience insight, key message, tone, content angles,
and briefs for all deliverables. Do not invent statistics or product features.
Mark all factual claims as needing research.
Do not invent percentages, statistics, dates, testimonials, or product features.
"""
    plan = ollama_generate(plan_prompt, model, ollama_url)
    (OUTPUT_DIR / "01_plan.md").write_text(plan, encoding="utf-8")
    log_event(log_file, "Planner", "agent_completed", "01_plan.md")

    update("Researcher: searching the web")
    log_event(log_file, "Researcher", "agent_started")
    queries = [
        f"{brand} {theme} official information",
        f"{brand} {theme}",
        f"{brand} official",
    ]
    search_results = []
    query = queries[0]
    for candidate in queries:
        query = candidate
        log_event(log_file, "Researcher", "tool_call", f"DuckDuckGo Search: {candidate}")
        connection.execute(
            "INSERT INTO tool_calls (run_id, agent, tool, query, created_at) VALUES (?, ?, ?, ?, ?)",
            (run_id, "Researcher", "DuckDuckGo Search", candidate, utc_now()),
        )
        try:
            search_results = duckduckgo_search(candidate)
        except Exception as exc:
            search_results = []
            log_event(log_file, "Researcher", "tool_error", str(exc))
        if search_results:
            break
    for item in search_results:
        for field in ("title", "snippet"):
            original = str(item.get(field, ""))
            _, findings = safe_research_text(original)
            if findings:
                item[field] = "[Untrusted content: suspicious instructions omitted]"
                log_event(log_file, "Researcher", "security_finding", "Prompt-injection-like instructions detected")
    connection.commit()
    allowed_urls = {item["url"] for item in search_results if item.get("url")}
    research_prompt = f"""
You are the Researcher Agent. Use only these search results and do not invent sources.
Campaign:
{campaign}
Plan:
{plan}
Search results JSON:
{json.dumps(search_results, ensure_ascii=False)}
Produce a research brief using only the supplied Search results JSON.
For every factual finding, copy the exact title, exact URL, and a short paraphrase
of the supplied snippet; do not invent, rewrite, shorten, or replace URLs.
Do not use any URL that is not present in Search results JSON.
If the snippets do not support a claim, explicitly say "Not established".
Do not repeat unsupported percentages or statistics unless a supplied snippet contains them.
Return factual findings, what the sources do NOT establish, safe content angles,
and open-source gaps. Clearly distinguish facts from suggestions.
"""
    research = ollama_generate(research_prompt, model, ollama_url)
    research = sanitize_source_urls(research, allowed_urls)
    source_inventory = "\n".join(
        f"- Title: {item['title']}\n  URL: {item['url']}\n  Search snippet: {item['snippet']}"
        for item in search_results
    )
    if not source_inventory:
        source_inventory = "- No search results were returned."
    research = (
        f"{research}\n\n## Verbatim Search Source Inventory\n"
        f"{source_inventory}\n\n"
        "## Grounding rule\n"
        "Only cite URLs from the inventory above. Search snippets are leads, not proof "
        "that a claim is accurate. Treat details not established by a snippet as "
        "needs verification."
    )
    (OUTPUT_DIR / "02_research.md").write_text(research, encoding="utf-8")
    log_event(log_file, "Researcher", "agent_completed", "02_research.md")

    update("Writer: drafting content")
    log_event(log_file, "Writer", "agent_started")
    writer_prompt = f"""
You are the Writer Agent. Write the complete weekly pack.
Campaign:
{campaign}
Plan:
{plan}
Research:
{research}
Create one blog (500-700 words), exactly three distinct social posts,
and one professional newsletter. Attach source URLs to factual claims.
Do not add unsupported facts, testimonials, guarantees, or official endorsement claims.
Never use a percentage or statistic unless it appears verbatim in the Verbatim Search
Source Inventory. If evidence is insufficient, omit the claim or phrase it as a suggestion.
Label every deliverable.
Do not invent links or URLs. Only use URLs from the Verbatim Search Source Inventory.
If a source URL is not available, do not include a link.
"""
    draft = ollama_generate(writer_prompt, model, ollama_url)
    draft = sanitize_source_urls(draft, allowed_urls)
    (OUTPUT_DIR / "03_writer_draft.md").write_text(draft, encoding="utf-8")
    log_event(log_file, "Writer", "agent_completed", "03_writer_draft.md")

    update("Reviewer: fact-checking and correcting")
    log_event(log_file, "Reviewer", "agent_started")
    reviewer_prompt = f"""
You are the Reviewer Agent. Compare the draft only against the supplied research.
Research:
{research}
Draft:
{draft}
Return:
1. PASS / NEEDS REVISION
2. Unsupported, exaggerated, misleading, or uncited claims
3. Exact corrections
4. A final clean revised content pack
Remove or rewrite claims that cannot be verified. Preserve source URLs for supported facts.
Treat the Verbatim Search Source Inventory as the only evidence set.
"""
    review = ollama_generate(reviewer_prompt, model, ollama_url)
    review = sanitize_source_urls(review, allowed_urls)
    (OUTPUT_DIR / "04_review_and_final.md").write_text(review, encoding="utf-8")
    log_event(log_file, "Reviewer", "agent_completed", "04_review_and_final.md")

    unsupported_prompt = f"""
Create an Unsupported-Claim Detection Report only from the research and draft.
Research:
{research}
Draft:
{draft}
Reviewer:
{review}

Use this structure:
# Unsupported-Claim Detection Report
## Summary
## Claims Reviewed
For each claim, list: claim; status (Supported / Unsupported / Needs verification);
source or "No source supplied"; required action.
Do not invent evidence or claim a source supports something it does not establish.
"""
    unsupported_report = ollama_generate(unsupported_prompt, model, ollama_url)
    unsupported_report = sanitize_source_urls(unsupported_report, allowed_urls)
    unsupported_report = (
        unsupported_report
        + "\n\n## Deterministic Grounding Screen\n"
        + deterministic_claim_report(draft, search_results)
    )
    (OUTPUT_DIR / "05_unsupported_claim_report.md").write_text(unsupported_report, encoding="utf-8")
    log_event(log_file, "Reviewer", "report_completed", "05_unsupported_claim_report.md")

    final_pack = f"""# ContentFlow AI — Weekly Content Pack

## Campaign plan
{plan}

## Research brief
{research}

## Reviewer report and final pack
{review}

## Unsupported-claim detection report
{unsupported_report}
"""
    (OUTPUT_DIR / "final_content_pack.md").write_text(final_pack, encoding="utf-8")
    log_event(log_file, "System", "workflow_completed", run_id)

    docx_path = write_docx(OUTPUT_DIR, final_pack)
    connection.execute(
        "INSERT OR REPLACE INTO runs "
        "(id, created_at, brand, status, plan, research, draft, review, unsupported_report, "
        "business, audience, theme, model, output_dir, docx) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            run_id,
            utc_now(),
            brand,
            "completed",
            plan,
            research,
            draft,
            review,
            unsupported_report,
            business,
            audience,
            theme,
            model,
            str(OUTPUT_DIR),
            str(docx_path) if docx_path else "",
        ),
    )
    connection.commit()
    connection.close()

    update("Workflow complete")
    return {
        "run_id": run_id,
        "output_dir": str(OUTPUT_DIR),
        "docx": str(docx_path) if docx_path else None,
        "plan": plan,
        "research": research,
        "draft": draft,
        "review": review,
    }
