import { createEvent, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { expectNoBlockingA11yViolations } from "@/test/axe";
import { apiClient } from "@/api/client";
import type { ReaderRun } from "@/api/runtimeReader";
import { ATTACH_WARNING, ATTACH_WARNING_MANY, ATTACHMENT_REFUSALS } from "../attachments/AttachedImages";
import { TOO_MANY } from "../attachments/useAttachments";
import { RuntimeReader } from "./RuntimeReader";

const run = (over: Partial<ReaderRun> = {}) => ({
  protocol: "runs-reader-1", id: "r1", conversation_id: "c", version: 1, depth: "ordinary", awaiting_reader: false,
  sources_available: true, plan: null, context: null, base_revision: 0, state: "completed", kind: "ask",
  question: "What is this?", capabilities: { manual_compaction: false }, attachments: [], ...over,
}) as unknown as ReaderRun;

const photo = (name = "chart.png", type = "image/png", size = 10) => {
  const file = new File(["x"], name, { type });
  Object.defineProperty(file, "size", { value: size });
  return file;
};

let stored: ReaderRun[];
let submitted: ReaderRun;

beforeEach(() => {
  let urls = 0;
  URL.createObjectURL = vi.fn(() => `blob:${++urls}`);
  URL.revokeObjectURL = vi.fn();
  stored = [];
  submitted = run();
});
afterEach(() => vi.restoreAllMocks());

function server() {
  let uploads = 0;
  const post = vi.spyOn(apiClient, "post").mockImplementation(async (path) => {
    if (path === "/ai/attachments/") return { data: { id: `image-${++uploads}`, width: 8, height: 8 } };
    stored = [submitted];
    return { data: submitted };
  });
  const get = vi.spyOn(apiClient, "get").mockImplementation(async (path) => (
    String(path).startsWith("/ai/attachments/") ? { data: new Blob(["x"]) }
      : { data: { protocol: "runs-reader-1", id: "c", revision: 1, runs: stored, turns: [] } }));
  const remove = vi.spyOn(apiClient, "delete").mockResolvedValue({ data: undefined });
  const asked = () => post.mock.calls.filter(([path]) => path === "/ai/runtime/runs").map(([, body]) => body);
  return { post, get, remove, asked };
}

const open = (props = {}) => render(<MemoryRouter><RuntimeReader {...props} /></MemoryRouter>);
const box = () => screen.getByRole("textbox");
const picker = () => screen.getByLabelText("Choose images", { selector: "input" });
const tray = () => screen.getByRole("group", { name: "Images to send with your question" });
const ready = () => waitFor(() => expect(screen.queryByText(/^Attaching /)).not.toBeInTheDocument());

test("chosen images show with the warning, go with the question in order, and leave the box", async () => {
  const user = userEvent.setup();
  const { asked } = server();
  const { container } = open();
  await user.upload(picker(), photo("one.png"));
  expect(within(tray()).getByText(ATTACH_WARNING)).toBeInTheDocument();
  await user.upload(picker(), photo("two.jpg", "image/jpeg"));
  expect(within(tray()).getByText(ATTACH_WARNING_MANY)).toBeInTheDocument();
  await ready();
  await expectNoBlockingA11yViolations(container);
  submitted = run({ attachments: ["image-1", "image-2"] });
  await user.type(box(), "What is this?{Enter}");
  expect(asked()).toEqual([expect.objectContaining({ question: "What is this?", attachments: ["image-1", "image-2"] })]);
  const sent = await screen.findByRole("list", { name: "Images sent with this question" });
  expect(await within(sent).findByRole("img", { name: "Your image 2" })).toBeInTheDocument();
  expect(screen.queryByRole("group", { name: "Images to send with your question" })).not.toBeInTheDocument();
});

test("a question without images sends none, and one with images still needs words", async () => {
  const user = userEvent.setup();
  const { asked } = server();
  open();
  await user.upload(picker(), photo());
  await ready();
  expect(screen.getByRole("button", { name: "Send message" })).toBeDisabled();
  await user.click(screen.getByRole("button", { name: "Remove image 1" }));
  await user.type(box(), "Hello?{Enter}");
  await waitFor(() => expect(asked()).toHaveLength(1));
  expect(asked()[0]).not.toHaveProperty("attachments");
});

test("removing an image deletes it at once, even one still uploading", async () => {
  const user = userEvent.setup();
  const { post, remove } = server();
  open();
  await user.upload(picker(), photo("one.png"));
  await ready();
  await user.click(screen.getByRole("button", { name: "Remove image 1" }));
  expect(remove).toHaveBeenCalledWith("/ai/attachments/image-1/");
  let finish: (value: unknown) => void = () => undefined;
  post.mockImplementationOnce(() => new Promise((resolve) => { finish = resolve; }));
  await user.upload(picker(), photo("slow.png"));
  expect(await screen.findByText("Attaching slow.png")).toBeInTheDocument();
  await user.type(box(), "Too soon?{Enter}");
  expect(box()).toHaveValue("Too soon?");
  await user.click(screen.getByRole("button", { name: "Remove image 1" }));
  finish({ data: { id: "late", width: 8, height: 8 } });
  await waitFor(() => expect(remove).toHaveBeenCalledWith("/ai/attachments/late/"));
});

test("files that cannot be attached say why and upload nothing", async () => {
  const user = userEvent.setup({ applyAccept: false });
  const { post } = server();
  open();
  await user.upload(picker(), [photo("notes.pdf", "application/pdf"), photo("huge.png", "image/png", 11 * 1024 * 1024)]);
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "notes.pdf is not a JPEG or PNG image. huge.png is larger than 10 MB. Choose a smaller one.");
  expect(post).not.toHaveBeenCalled();
});

test("ten is the most", async () => {
  const user = userEvent.setup();
  const { post } = server();
  open();
  await user.upload(picker(), Array.from({ length: 11 }, (_, n) => photo(`${n}.png`)));
  await ready();
  expect(post).toHaveBeenCalledTimes(10);
  expect(within(tray()).getAllByRole("img")).toHaveLength(10);
  expect(screen.getByRole("alert")).toHaveTextContent(TOO_MANY);
  expect(screen.getByRole("button", { name: TOO_MANY })).toBeDisabled();
});

test("the server's own reason is shown when it refuses an upload", async () => {
  const user = userEvent.setup();
  const { post } = server();
  post.mockRejectedValueOnce({ response: { status: 400, data: { image: ["This file can't be read as an image."] } } });
  open();
  await user.upload(picker(), photo("broken.png"));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "broken.png was not attached. This file can't be read as an image.");
  expect(screen.queryByRole("img", { name: /broken/ })).not.toBeInTheDocument();
});

test("a pasted image is attached; text copied with a picture of itself stays text", async () => {
  const { post } = server();
  open();
  const paste = (text: string) => {
    const event = createEvent.paste(box(), { clipboardData: { files: [photo("pasted.png")], getData: () => text } });
    fireEvent(box(), event);
    return event.defaultPrevented;
  };
  expect(paste("a sentence")).toBe(false);
  expect(post).not.toHaveBeenCalled();
  expect(paste("")).toBe(true);
  expect(await screen.findByRole("img", { name: "Image 1: pasted.png" })).toBeInTheDocument();
});

test("an image dropped on the box is attached", async () => {
  server();
  open();
  fireEvent.drop(box(), { dataTransfer: { types: ["Files"], files: [photo("dropped.png")] } });
  expect(await screen.findByRole("img", { name: "Image 1: dropped.png" })).toBeInTheDocument();
});

test.each(Object.entries(ATTACHMENT_REFUSALS))("%s puts the question and its images back with the reason", async (code, message) => {
  const user = userEvent.setup();
  const { post } = server();
  open();
  await user.upload(picker(), photo());
  await ready();
  post.mockRejectedValueOnce({ isAxiosError: true, response: { status: 422, data: { status: code } } });
  await user.type(box(), "What is this?{Enter}");
  expect(await screen.findByRole("alert")).toHaveTextContent(message);
  expect(box()).toHaveValue("What is this?");
  expect(await within(tray()).findByRole("img", { name: "Image 1" })).toBeInTheDocument();
});

test("stopping a question puts its images back, and sending it again sends them", async () => {
  const user = userEvent.setup();
  const { post, asked } = server();
  stored = [run({ state: "running", attachments: ["kept"] })];
  open({ conversationId: "c" });
  post.mockResolvedValueOnce({ data: run({ state: "cancelled", attachments: ["kept"] }) });
  await user.click(await screen.findByRole("button", { name: "Stop research" }));
  await waitFor(() => expect(box()).toHaveValue("What is this?"));
  expect(await within(tray()).findByRole("img", { name: "Image 1" })).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Send message" }));
  await waitFor(() => expect(asked()).toHaveLength(1));
  expect(asked()[0]).toMatchObject({ attachments: ["kept"], conversation_id: "c" });
});

test("asking a question again sends the images it was first asked with", async () => {
  const user = userEvent.setup();
  const { asked } = server();
  stored = [run({ attachments: ["kept"] })];
  open({ conversationId: "c" });
  await user.click(await screen.findByRole("button", { name: /ask again/i }));
  await waitFor(() => expect(asked()).toHaveLength(1));
  expect(asked()[0]).toMatchObject({ question: "What is this?", attachments: ["kept"], conversation_id: "c" });
});

test("leaving deletes what was not sent", async () => {
  const user = userEvent.setup();
  const { remove } = server();
  const { unmount } = open();
  await user.upload(picker(), photo());
  await ready();
  unmount();
  expect(remove).toHaveBeenCalledWith("/ai/attachments/image-1/");
});
