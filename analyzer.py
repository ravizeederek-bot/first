import anthropic

MAX_KNOWLEDGE_BASE_CHARS = 60000

ISSUE_TYPES = ("typo", "duplicate", "keyword_density", "awkward_phrasing")

REPORT_ISSUES_TOOL = {
    "name": "report_issues",
    "description": "Report content QA issues found in the submitted text.",
    "input_schema": {
        "type": "object",
        "properties": {
            "issues": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "issue_type": {
                            "type": "string",
                            "enum": list(ISSUE_TYPES),
                            "description": (
                                "typo = spelling/grammar error; "
                                "duplicate = repeats itself, or repeats/paraphrases text already "
                                "on the client's site; "
                                "keyword_density = a term/phrase repeated so often it reads as "
                                "keyword stuffing; "
                                "awkward_phrasing = unnatural or robotic sentence construction"
                            ),
                        },
                        "excerpt": {
                            "type": "string",
                            "description": "The exact problematic text, quoted verbatim from the submission.",
                        },
                        "suggestion": {
                            "type": "string",
                            "description": "A concrete rewritten version that fixes the issue.",
                        },
                        "explanation": {
                            "type": "string",
                            "description": "One short sentence on why this is an issue.",
                        },
                    },
                    "required": ["issue_type", "excerpt", "suggestion", "explanation"],
                },
            }
        },
        "required": ["issues"],
    },
}

SYSTEM_PROMPT = """You are a strict content QA proofreader for an SEO agency. You review \
newly written content before it gets published on a client's website.

You ONLY flag issues in these four categories, nothing else:
1. typo - spelling or grammatical errors.
2. duplicate - a sentence/passage that repeats itself within the submitted content, or that \
duplicates or closely paraphrases text already published on the client's site (given to you \
below as the knowledge base).
3. keyword_density - a term or phrase repeated so often that it reads as unnatural keyword \
stuffing rather than natural writing.
4. awkward_phrasing - sentences that are unnatural, robotic, confusing, or awkwardly \
constructed, inconsistent with the tone/voice used elsewhere on the client's site.

You must NEVER comment on SEO strategy: no keyword targeting suggestions, no meta description \
advice, no backlink or link-building talk, no content structure/heading strategy, no advice on \
what topics to cover. Those are explicitly out of scope. Only the four cosmetic/quality \
categories above.

If the submitted content has no issues, return an empty issues list. Do not invent issues just \
to have something to report. Each "excerpt" must be an exact, verbatim quote from the submitted \
content so a human can locate it by searching for it."""


def build_knowledge_base_text(pages):
    if not pages:
        return "(no crawled content available for this client site)"

    parts = []
    total_length = 0
    for page in pages:
        chunk = f"--- Page: {page['title']} ({page['url']}) ---\n{page['text']}\n"
        if total_length + len(chunk) > MAX_KNOWLEDGE_BASE_CHARS:
            break
        parts.append(chunk)
        total_length += len(chunk)
    return "\n".join(parts)


def analyze_content(api_key, model, client_site_name, knowledge_base_pages, submitted_content):
    """Calls Claude to QA the submitted content against the client's knowledge base.

    Returns a list of dicts: {issue_type, excerpt, suggestion, explanation}
    """
    knowledge_base_text = build_knowledge_base_text(knowledge_base_pages)

    user_message = f"""CLIENT: {client_site_name}

KNOWLEDGE BASE (existing site content — reference for tone, terminology, and duplication checks):
{knowledge_base_text}

SUBMITTED CONTENT TO QA:
\"\"\"
{submitted_content}
\"\"\"

Analyze the submitted content and report all issues using the report_issues tool."""

    client = anthropic.Anthropic(api_key=api_key)
    response = client.messages.create(
        model=model,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        tools=[REPORT_ISSUES_TOOL],
        tool_choice={"type": "tool", "name": "report_issues"},
        messages=[{"role": "user", "content": user_message}],
    )

    for block in response.content:
        if block.type == "tool_use" and block.name == "report_issues":
            issues = block.input.get("issues", [])
            return [issue for issue in issues if issue.get("issue_type") in ISSUE_TYPES]

    return []
