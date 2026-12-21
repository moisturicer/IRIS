"""An OpenAI-compatible chat-completions vendor answering Ragas's prompts offline (IR-1427).

Replies are schema-valid and sized like a real grader's: statements are the
answer's own sentences and every verdict carries a one-sentence reason. Usage is
counted with the vendored Qwen2 tokenizer, so token figures are estimates of a
real grader's, not its bill.
"""

import json
import re

import httpx2

from apps.ai.chunking.tokens import count_tokens

BASE_URL = "https://grader.invalid/api/v1"

STATEMENTS = "StatementGeneratorOutput"
CLAIMS = "ClaimDecompositionOutput"
VERDICTS = "NLIStatementOutput"
ATTRIBUTION = "ContextRecallOutput"
_TITLES = (VERDICTS, CLAIMS, STATEMENTS, ATTRIBUTION)
_INPUT = re.compile(r"Now perform the same with the following input\s*input:\s*(\{.*\})\s*Output:",
                    re.S)
_REASON = ("The context states this directly in the cited passage, using the same quantity "
           "and the same object, so the statement can be inferred from it.")

#: A scripted fault: an HTTP status, or ``MALFORMED`` for a reply that breaks the schema.
MALFORMED = "malformed"


def sentences(text: str) -> list[str]:
    text = re.sub(r"\s*\[\d+\]", "", text or "")
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def _reply_for(title: str, given: dict) -> dict:
    if title == STATEMENTS:
        return {"statements": sentences(given.get("answer", ""))}
    if title == CLAIMS:
        return {"claims": sentences(given.get("response", ""))}
    if title == ATTRIBUTION:
        return {"classifications": [{"statement": s, "reason": _REASON, "attributed": 1}
                                    for s in sentences(given.get("answer", ""))]}
    return {"statements": [{"statement": s, "reason": _REASON, "verdict": 1}
                           for s in given.get("statements", [])]}


class RecordedVendor:
    """``handle(request)`` answers one chat completion; ``faults`` are used up first."""

    def __init__(self, faults=()):
        self.faults = list(faults)
        self.requests: list[dict] = []

    def transport(self) -> httpx2.MockTransport:
        return httpx2.MockTransport(self.handle)

    def handle(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        self.requests.append(body)
        fault = self.faults.pop(0) if self.faults else None
        if isinstance(fault, int):
            return httpx2.Response(fault, json={"error": {"message": "scripted", "code": fault}})
        text = json.dumps(body, ensure_ascii=False)
        title = next(t for t in _TITLES if t in text)
        found = _INPUT.findall("\n".join(str(m.get("content") or "") for m in body["messages"]
                                         if m["role"] == "user"))
        reply = _reply_for(title, json.loads(found[-1]) if found else {})
        if fault == MALFORMED:
            reply = {"unexpected": True}
        content = json.dumps(reply, ensure_ascii=False)
        message = {"role": "assistant", "content": content}
        if body.get("tools"):
            name = body["tools"][0]["function"]["name"]
            message = {"role": "assistant", "content": None, "tool_calls": [{
                "id": f"call_{len(self.requests)}", "type": "function",
                "function": {"name": name, "arguments": content}}]}
        prompt_tokens = sum(count_tokens(str(m.get("content") or "")) for m in body["messages"])
        prompt_tokens += count_tokens(json.dumps(body.get("tools") or body.get("response_format")
                                                 or ""))
        completion_tokens = count_tokens(content)
        return httpx2.Response(200, json={
            "id": f"r{len(self.requests)}", "object": "chat.completion", "created": 0,
            "model": body["model"],
            "choices": [{"index": 0, "message": message,
                         "finish_reason": "tool_calls" if body.get("tools") else "stop"}],
            "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
                      "total_tokens": prompt_tokens + completion_tokens}})
