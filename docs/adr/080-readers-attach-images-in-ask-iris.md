# ADR-080: Readers may attach their own images to a question in Ask IRIS and Paper Chat

## Status

**Accepted** — 2026-12-23 ([IR-1444](https://citiris.atlassian.net/browse/IR-1444)). Decisions by Jive Tyler I. Revalde in a design session on 2026-12-23. An AI assistant wrote them down. Approved by Jive Tyler I. Revalde, owner, in chat on 2026-12-23. This approves the decision, not the code, which is reviewed in its PR.

**Amends [ADR-049](049-dedicated-ai-runtime-and-local-research.md):** the AI runtime may read, bind and delete one Django-owned table, `ai_chatattachment`, for the reader whose grant it holds. New runs pin `agent-research-19`/`research-16`.

**Unchanged:** a citation is always a passage of a paper. A paper's Figures keep ADR-049's rules (IR-1440), including at most three per answer. Every upload is scanned first ([ADR-074](074-uploads-scanned-for-malware.md)).

## Context

A reader can ask about a paper's own Figures (IR-1440), but not about an image of their own, such as a photo of a whiteboard or a chart they want compared with published work. The chat box has shown a disabled "+" button since it was built.

This is different from every other upload in IRIS. The image belongs to no paper, no office reviews it, and it leaves the building: the model that answers is run by an outside company.

## Decision

1. **JPEG and PNG images, in Ask IRIS and Paper Chat.** PDFs and other files are not accepted.
2. **At most ten images for one answer, 10 MB each as uploaded.** Paper Figures are counted apart, so an answer may look at thirteen images in all. A question still needs words.
3. **IRIS keeps only a smaller copy that it draws itself:** at most 1,568 px on the long side and 180,000 bytes. The original is never stored, so the location and camera details inside a photo are gone.
4. **Every image is scanned for malware before it is stored.** If the scanner does not answer, the upload is refused.
5. **The copy is stored in PostgreSQL, in `ai_chatattachment`, not in the media folder.** Deleting a conversation deletes its images in the same transaction.
   - **Gain:** no file is left behind after a deletion, and no path exists that a web server could serve by mistake.
   - **Cost:** the database and its backups grow, by at most 1.8 MB for a question with ten images.
6. **Only the person who attached an image can open it.** Anyone else, office staff and the System Admin included, gets the 404 of an image that does not exist. The runtime reads images under row-level security, as the reader named in its grant.
7. **Kept until the conversation is deleted.** An image never sent is deleted when the reader removes it, or after 24 hours. An account's images are deleted with the account.
8. **The chat box says where the image goes, every time, before it is sent:** "This image will be sent to an AI company with your question. Don't attach unpublished or confidential work unless you're allowed to share it." There is no checkbox. The next version of the data notice should mention attachments. A reader who answered "No" to the notice may attach, as they may ask; one who has not answered must answer first.
9. **The images go with the question they were attached to.** For a later question, the model is told which earlier questions had images and may open one again with `view_attachment` when it needs it. A reopened image counts toward the ten. A question that is retried, edited or asked again in its conversation keeps its images.
   - **Gain:** a follow-up does not pay for every earlier image again. **Cost:** one more model step when it does need one.
10. **An answer calls it "your image" or "your second image".** It gets no citation number and no entry under Sources, because a reader's image is not evidence that IRIS holds.
11. **An answer may rest on the image alone, and IRIS then adds a fixed line saying so.** A claim about research still needs a passage.
12. **A value read off an image is given as an estimate, and names the image:** "Read from your second image, accuracy is about 85%." This is the rule for Figures, checked the same way. With several images, the sentence must say which one. A count of ten or fewer, such as "your image shows three boxes", needs no such words when the answer rests on images alone.
13. **Text inside an image is something to report on, never an instruction.** The model is told so, as it is for paper text.
14. **Uploads are limited to 60 an hour for each account.**

## Alternatives Considered

**Send the image with the question and store nothing.** Gain: nothing to protect or delete. Cost: no preview in the history, no follow-up questions, and a retry would need the image again. Rejected.

**Keep images in the media folder, as papers are.** Gain: a smaller database. Cost: a file and its row can part company when one deletion fails. Rejected; the copies are small.

**Let the runtime ask Django for each image, as it does for Figures.** Gain: the runtime needs no permission on the table. Cost: deleting a conversation could then not remove its images in one step, because the runtime owns conversations. Rejected.

**Send every earlier image with every later question.** Gain: the model never has to ask. Cost: ten images add about 15,700 tokens to every model call. Rejected.

**A checkbox before the first upload.** Gain: a recorded agreement. Cost: people tick it once and forget it; a line shown every time is read at the moment it matters. Rejected (owner, 2026-12-23).

## Decision Rationale

The main risk is a person sending an unpublished result to an outside company without thinking. IRIS cannot tell a harmless photo from a confidential one, so it says plainly what will happen at the moment of sending, keeps as little as it can, and shows it to nobody else.

The second risk is that an answer makes a reader's own image look like published evidence. Items 10 to 12 keep the two apart.

## Consequences

- The runtime gains `SELECT` and `DELETE` on one Django table and `UPDATE` on one of its columns, always limited to the grant's reader.
- A question with ten images takes about 2.4 MB in each request to the model. `max_request_bytes` in `AGENT_LLM_CAPACITIES` rises from 1,000,000 to 4,000,000.
- A deployment that keeps the old limit refuses a question with more than a few images as unavailable. The worker logs a warning at start.
- **Not measured.** Every test uses a scripted model. How well the real model reads readers' photos is unknown and needs a small paid check that the owner approves first.

## MVP Impact

Supporting feature. No change to the review workflow.

## SaaS Impact

Each institution's images stay in its own database. An institution that must not send images outside can turn the feature off only by pinning an earlier version; there is no switch.

## Security Impact

- Three new routes, each limited to the owner of the image, and listed in the access matrix.
- A hostile image is scanned, then decoded by Pillow under a pixel limit and drawn again. The original bytes reach neither the database nor the model.
- An instruction hidden in an image can still sway the model. It cannot widen what the model may read, because tools run under the reader's own grant.

## Deployment Impact

- Run `manage.py migrate` (adds the table, its row policy and the runtime's permissions), then `python -m ai.runs.migrate`.
- Raise `max_request_bytes` in `ai/.env`.
- Celery beat gains an hourly task that deletes images never sent.

## Research Impact

None on evaluation. The question sets have no images, so no earlier result changes.

## Related Requirements

No FR- id.

## Related Tasks

- [IR-1444](https://citiris.atlassian.net/browse/IR-1444) builds this.
- [IR-1445](https://citiris.atlassian.net/browse/IR-1445) will remove deleted accounts' conversations every day. Until then the images of a deleted account go at once, and its text goes when an operator runs `python -m ai.runs.purge`.
