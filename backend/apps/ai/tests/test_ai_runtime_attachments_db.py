"""A reader's own images from upload to answer, on real PostgreSQL (IR-1444, ADR-080).

Rows Django wrote are bound, read and deleted by the restricted `iris_ai_runtime`
login through the reader routes. The model is a recording one.
"""

import dataclasses
import json
import uuid

import pytest
from django.db import connection

from . import test_ai_runtime_runs_db as runs_db
from .corpus import make_user
from .test_ai_runtime_agent_loop_db import PIN, recording, reply
from .test_ai_runtime_research_db import paper
from .test_ai_runtime_selection_db import PUBLIC, chat_service, everywhere
from ai.agent.prompts import ATTACHMENTS_PREFIX  # noqa: E402
from ai.runs import public  # noqa: E402
from apps.ai.models import ChatAttachment  # noqa: E402

pytestmark = [pytest.mark.db_required, pytest.mark.django_db(transaction=True)]

runtime = runs_db.runtime
api = runs_db.api

PIN_17 = dataclasses.replace(PIN, prompt_version="agent-research-17", tool_version="research-15")
PIN_19 = dataclasses.replace(PIN, prompt_version="agent-research-19", tool_version="research-16")
ANSWER = "Your image shows a river."
RUNS, CONVERSATIONS = "/api/v1/ai/runs", "/api/v1/ai/conversations"


def image(owner, data=b"jpeg", conversation=None):
    return str(ChatAttachment.objects.create(owner=owner, data=data, media_type="image/jpeg", width=800, height=600,
                                             conversation_id=conversation).pk)


@pytest.fixture
def chat(api, runtime):
    """Starts a service answering with `responses`; returns the client and its recording provider."""
    client, holder = api

    def start(*responses, pin=PIN_19, drain=True):
        provider = recording(*(responses or [reply(ANSWER)] * 4))
        holder["service"] = chat_service(runtime, provider, pin=pin, drain=drain)
        return client, provider

    return start


def ask(client, headers, ids, key="image-0001", conversation=None, question="What does my image show?"):
    body = {"question": question, "attachments": ids}
    if conversation:
        opened = client.get(f"{CONVERSATIONS}/{conversation}", headers=headers).json()
        body |= {"conversation_id": conversation, "base_revision": opened["revision"]}
    return client.post(RUNS, headers={**headers, "Idempotency-Key": key}, json=body)


def shown(request):
    return [part["image_url"]["url"].rsplit(",", 1)[1] for m in request["messages"] if isinstance(m["content"], list)
            for part in m["content"] if part["type"] == "image_url"]


def counted(table):
    with connection.cursor() as cursor:
        cursor.execute(f"SELECT count(*) FROM iris_ai.{table}")
        return cursor.fetchone()[0]


def test_images_reach_the_model_in_order_and_come_back_with_the_turn(chat):
    client, provider = chat()
    reader = make_user("image-reader@cit.edu")
    first, second = image(reader, b"one"), image(reader, b"two")
    headers = everywhere(reader)
    response = ask(client, headers, [second, first])
    assert response.status_code == 201, response.text
    body = response.json()
    assert (body["state"], body["attachments"]) == ("completed", [second, first])
    assert shown(provider.requests[0]) == ["dHdv", "b25l"]

    opened = client.get(f"{CONVERSATIONS}/{body['conversation_id']}", headers=headers).json()
    [turn] = opened["turns"]
    assert turn["attachments"] == [second, first] and turn["citations"] == []
    assert turn["answer"].endswith("This answer comes from the images you attached, not from papers in IRIS.")
    assert set(ChatAttachment.objects.values_list("conversation_id", flat=True)) == {uuid.UUID(body["conversation_id"])}


@pytest.mark.parametrize("bad", ["another reader's", "already sent", "unknown"])
def test_an_image_that_is_not_the_readers_to_send_refuses_the_whole_question(chat, bad):
    client, provider = chat()
    reader, other = make_user("image-mine@cit.edu"), make_user("image-theirs@cit.edu")
    good = image(reader)
    wrong = {"another reader's": lambda: image(other), "already sent": lambda: image(reader, conversation=uuid.uuid4()),
             "unknown": lambda: str(uuid.uuid4())}[bad]()
    response = ask(client, everywhere(reader), [good, wrong])
    assert response.status_code in (409, 422), response.text
    assert response.json()["status"] == "attachments_unavailable"
    assert ChatAttachment.objects.get(pk=good).conversation_id is None
    assert provider.requests == [] and (counted("ask_run"), counted("conversation")) == (0, 0)


def test_more_than_ten_or_a_repeated_image_is_refused(chat):
    client, _ = chat()
    reader = make_user("image-many@cit.edu")
    ids = [image(reader) for _ in range(11)]
    headers = everywhere(reader)
    assert ask(client, headers, ids).status_code == 422
    assert ask(client, headers, [ids[0], ids[0]]).status_code == 422
    assert ask(client, headers, ids[:10]).status_code == 201


def test_sending_the_same_question_again_is_the_same_run(chat):
    client, provider = chat()
    reader = make_user("image-replay@cit.edu")
    one, other = image(reader), image(reader)
    headers = everywhere(reader)
    first = ask(client, headers, [one]).json()
    again = ask(client, headers, [one])
    assert again.status_code < 300 and again.json()["id"] == first["id"] and len(provider.requests) == 1
    assert ask(client, headers, [other]).status_code == 409


def test_a_model_that_cannot_be_sent_images_refuses_before_a_run_exists(chat):
    client, provider = chat(pin=PIN_17)
    reader = make_user("image-old-pin@cit.edu")
    one = image(reader)
    response = ask(client, everywhere(reader), [one])
    assert response.json()["status"] == "attachments_unsupported", response.text
    assert ChatAttachment.objects.get(pk=one).conversation_id is None and counted("ask_run") == 0


def test_a_later_question_opens_an_earlier_image_again(chat):
    again = {"choices": [{"finish_reason": "tool_calls", "message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": "v", "type": "function", "function": {"name": "view_attachment",
                                                     "arguments": json.dumps({"turn": 1, "image": 2})}}]}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5}}
    client, provider = chat(reply(ANSWER), again, reply("Your second image shows a dam."))
    reader = make_user("image-later@cit.edu")
    headers = everywhere(reader)
    first = ask(client, headers, [image(reader, b"one"), image(reader, b"two")]).json()
    later = ask(client, headers, [], key="image-0002", conversation=first["conversation_id"], question="And the second?")
    assert later.json()["state"] == "completed", later.text
    _, listed, opened = provider.requests
    assert shown(listed) == [] and shown(opened) == ["dHdv"]
    assert any(str(m["content"]).startswith(ATTACHMENTS_PREFIX) for m in listed["messages"])
    assert public.TOOL_STEPS["view_attachment"] == ("read", "Looked at an earlier image")


def test_a_question_asked_again_in_its_conversation_keeps_its_images(chat):
    client, provider = chat()
    reader = make_user("image-again@cit.edu")
    headers = everywhere(reader)
    one = image(reader)
    first = ask(client, headers, [one]).json()
    again = ask(client, headers, [one], key="image-0002", conversation=first["conversation_id"], question="Look again.")
    assert again.json()["state"] == "completed", again.text
    assert shown(provider.requests[-1]) == ["anBlZw=="]
    assert ask(client, headers, [one], key="image-0003").status_code == 422


def test_deleting_the_conversation_deletes_its_images_and_no_others(chat):
    client, _ = chat()
    reader = make_user("image-delete@cit.edu")
    headers = everywhere(reader)
    sent, unsent = image(reader), image(reader)
    body = ask(client, headers, [sent]).json()
    assert client.delete(f"{CONVERSATIONS}/{body['conversation_id']}", headers=headers).status_code < 300
    assert [str(pk) for pk in ChatAttachment.objects.values_list("pk", flat=True)] == [unsent]


def test_images_deleted_before_the_run_starts_end_it_and_retry_keeps_them(chat, runtime):
    client, provider = chat(drain=False)
    reader = make_user("image-gone@cit.edu")
    headers = everywhere(reader)
    one = image(reader)
    queued = ask(client, headers, [one]).json()
    assert client.post(f"{RUNS}/{queued['id']}/cancel", headers=headers).status_code < 300
    client, provider = chat()
    retried = client.post(f"{RUNS}/{queued['id']}/retry", headers={**headers, "Idempotency-Key": "image-retry1"})
    assert retried.json()["attachments"] == [one], retried.text
    assert shown(provider.requests[0]) == ["anBlZw=="]


def test_images_erased_with_the_account_are_never_answered_around(chat, runtime):
    client, _ = chat(drain=False)
    reader = make_user("image-erased@cit.edu")
    headers = everywhere(reader)
    one = image(reader)
    queued = ask(client, headers, [one]).json()
    ChatAttachment.objects.filter(pk=one).delete()
    provider = recording(reply(ANSWER))
    runs_db.run(chat_service(runtime, provider, pin=PIN_19, drain=False).run_next())
    body = client.get(f"{RUNS}/{queued['id']}", headers=headers).json()
    assert body["state"] not in ("completed", "queued") and provider.requests == []


def test_the_runtime_reads_only_the_images_of_the_reader_it_answers(chat, runtime):
    client, provider = chat()
    reader, other = make_user("image-a@cit.edu"), make_user("image-b@cit.edu")
    body = ask(client, everywhere(reader), [image(reader, b"mine")]).json()
    # Another reader's row in the same Conversation, which only a bug could write, is never sent.
    image(other, b"theirs", conversation=body["conversation_id"])
    assert client.get(f"{CONVERSATIONS}/{body['conversation_id']}", headers=everywhere(other)).status_code == 404
    assert ChatAttachment.objects.filter(owner=other).count() == 1

    async def seen():
        import asyncpg
        conn = await asyncpg.connect(runtime)
        try:
            return await conn.fetchval("SELECT count(*) FROM public.ai_chatattachment")
        finally:
            await conn.close()

    assert runs_db.run(seen()) == 0


def test_a_paper_chat_takes_images_too(chat):
    from .test_ai_runtime_selection_db import scoped

    client, provider = chat()
    reader = make_user("image-paper@cit.edu")
    record = paper("Delta flooding", {2: [("Methods", "We surveyed households.")]})
    body = ask(client, scoped(reader, record), [image(reader)]).json()
    assert body["state"] == "completed" and shown(provider.requests[0]) == ["anBlZw=="]
    assert PUBLIC
