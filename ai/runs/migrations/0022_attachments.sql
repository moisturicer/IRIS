-- A reader's own images, sent with a question (IR-1444, ADR-080).
-- Ids in the order attached; the images are rows of public.ai_chatattachment, which
-- Django writes and this runtime binds to the Conversation and deletes with it.
ALTER TABLE iris_ai.ask_run ADD COLUMN attachments uuid[] NOT NULL DEFAULT '{}';
ALTER TABLE iris_ai.turn ADD COLUMN attachments uuid[] NOT NULL DEFAULT '{}';
