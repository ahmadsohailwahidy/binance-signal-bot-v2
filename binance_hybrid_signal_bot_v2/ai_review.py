import json
import requests
from config import OPENAI_API_KEY, OPENAI_MODEL, AI_REQUIRED, AI_MIN_CONFIDENCE

SCHEMA = {
    "type": "object",
    "properties": {
        "decision": {"type": "string", "enum": ["APPROVE", "REJECT"]},
        "confidence": {"type": "integer", "minimum": 0, "maximum": 100},
        "reason": {"type": "string"}
    },
    "required": ["decision", "confidence", "reason"],
    "additionalProperties": False
}

def review_candidate(candidate):
    if not OPENAI_API_KEY:
        if AI_REQUIRED:
            return {"approved": False, "confidence": 0, "reason": "AI key missing; fail-closed"}
        return {"approved": True, "confidence": 0, "reason": "AI disabled by configuration"}

    instructions = (
        "You are a cautious market-setup reviewer. Review only the supplied structured "
        "market snapshot. Do not invent prices, indicators, news, or future outcomes. "
        "Approve only when the multi-timeframe context is coherent and the setup is not "
        "obviously extended or contradictory. Reject uncertainty. This is a signal-only "
        "paper research system, not financial advice."
    )
    payload = {
        "candidate": candidate,
        "task": "Return APPROVE or REJECT. Assess alignment, momentum, volatility and whether "
                "the proposed entry/stop/target are internally coherent. Do not change levels."
    }
    body = {
        "model": OPENAI_MODEL,
        "instructions": instructions,
        "input": json.dumps(payload, separators=(",", ":")),
        "text": {
            "format": {
                "type": "json_schema",
                "name": "signal_review",
                "strict": True,
                "schema": SCHEMA
            }
        },
        "max_output_tokens": 180
    }
    try:
        response = requests.post(
            "https://api.openai.com/v1/responses",
            headers={"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"},
            json=body, timeout=35
        )
        response.raise_for_status()
        data = response.json()
        output_text = data.get("output_text")
        if not output_text:
            chunks = []
            for item in data.get("output", []):
                if item.get("type") == "message":
                    chunks.extend(part.get("text", "") for part in item.get("content", [])
                                  if part.get("type") == "output_text")
            output_text = "".join(chunks)
        result = json.loads(output_text)
        confidence = int(result["confidence"])
        approved = result["decision"] == "APPROVE" and confidence >= AI_MIN_CONFIDENCE
        reason = str(result["reason"])[:400]
        if not approved and result["decision"] == "APPROVE":
            reason = f"Confidence below configured threshold ({confidence} < {AI_MIN_CONFIDENCE})"
        return {"approved": approved, "confidence": confidence, "reason": reason}
    except Exception as exc:
        # AI failure must never silently allow a trade signal through.
        return {"approved": False, "confidence": 0, "reason": f"AI review failed; rejected ({type(exc).__name__})"}
