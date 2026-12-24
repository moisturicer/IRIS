/**
 * Tests for the modal focus-trap seam (IR-158): the wrap-around and the "focus already escaped" recovery
 * are easy to get wrong and invisible in a screenshot. Plain strings stand in for elements.
 */

import { nextTrapFocus, oneStopPerRadioGroup, tabbableWithin } from "./focusTrap";
import { afterEach, expect, test, vi } from "vitest";
import { pretendLaidOut } from "@/test/layout";


function assertEqual<T>(actual: T, expected: T, what: string) {
  if (actual !== expected) {
    throw new Error(`${what}: expected ${String(expected)}, got ${String(actual)}`);
  }
}

const FWD = false;
const BACK = true;

// Strings stand in for elements; only identity and position are compared.
const panel = ["close", "input", "confirm"];

test("Tab moves to the next element", () => {
  assertEqual(nextTrapFocus(panel, "close", FWD), "input", "close -> input");
  assertEqual(nextTrapFocus(panel, "input", FWD), "confirm", "input -> confirm");
});

test("Tab from the last element wraps to the first", () => {
  assertEqual(nextTrapFocus(panel, "confirm", FWD), "close", "confirm wraps to close");
});

test("Shift+Tab moves to the previous element", () => {
  assertEqual(nextTrapFocus(panel, "confirm", BACK), "input", "confirm -> input");
  assertEqual(nextTrapFocus(panel, "input", BACK), "close", "input -> close");
});

test("Shift+Tab from the first element wraps to the last", () => {
  assertEqual(nextTrapFocus(panel, "close", BACK), "confirm", "close wraps to confirm");
});

test("focus that has escaped the dialog is pulled back inside", () => {
  // Focus moved behind the backdrop: `current` is not in the list, and Tab must land back in the panel.
  assertEqual(nextTrapFocus(panel, "page-link-behind-backdrop", FWD), "close",
    "forward recovery lands on the first element");
  assertEqual(nextTrapFocus(panel, "page-link-behind-backdrop", BACK), "confirm",
    "backward recovery lands on the last element");
});

test("nothing focused yet behaves like focus escaped", () => {
  assertEqual(nextTrapFocus(panel, null, FWD), "close", "forward from nothing");
  assertEqual(nextTrapFocus(panel, null, BACK), "confirm", "backward from nothing");
});

test("a lone focusable element keeps focus on itself in both directions", () => {
  assertEqual(nextTrapFocus(["only"], "only", FWD), "only", "forward stays put");
  assertEqual(nextTrapFocus(["only"], "only", BACK), "only", "backward stays put");
});

test("a panel with nothing focusable traps nothing", () => {
  // Returning null lets the caller decline to preventDefault, rather than
  // swallowing Tab and stranding the user in a dialog with no exit.
  assertEqual(nextTrapFocus([], "close", FWD), null, "forward on an empty panel");
  assertEqual(nextTrapFocus([], null, BACK), null, "backward on an empty panel");
});

function radio(name: string, value: string, checked = false): HTMLInputElement {
  const input = document.createElement("input");
  input.type = "radio";
  input.name = name;
  input.value = value;
  input.checked = checked;
  return input;
}

test("a radio group with a checked option is one stop: the checked one", () => {
  const close = document.createElement("button");
  const [a, b, c] = [radio("type", "a"), radio("type", "b", true), radio("type", "c")];
  const next = document.createElement("button");

  expect(oneStopPerRadioGroup([close, a, b, c, next])).toEqual([close, b, next]);
});

test("a radio group with nothing checked is one stop: the first", () => {
  const [a, b] = [radio("type", "a"), radio("type", "b")];

  expect(oneStopPerRadioGroup([a, b])).toEqual([a]);
});

test("two groups are two stops, and other controls are untouched", () => {
  const [a, b] = [radio("one", "a", true), radio("one", "b")];
  const [x, y] = [radio("two", "x"), radio("two", "y", true)];
  const box = document.createElement("input");
  box.type = "checkbox";

  expect(oneStopPerRadioGroup([a, b, box, x, y])).toEqual([a, box, y]);
});

// `pretendLaidOut` gets past jsdom's missing layout, which leaves the
// closed-details rule deciding -- the rule Chrome needs, because it hides a
// closed details' content without `display: none`, so the layout check alone
// passes it.
function laidOut(html: string): HTMLElement {
  pretendLaidOut();
  const root = document.createElement("div");
  root.innerHTML = html;
  document.body.append(root);
  return root;
}

afterEach(() => {
  vi.restoreAllMocks();
  document.body.innerHTML = "";
});

const ids = (els: HTMLElement[]) => els.map((el) => el.id);

test("a closed details offers only its summary; Tab from it reaches the control after", () => {
  const root = laidOut(`
    <details id="more">
      <summary id="summary">More details</summary>
      <select id="classification"><option>x</option></select>
      <select id="psced"><option>y</option></select>
    </details>
    <button id="cancel">Cancel</button>
    <button id="save">Save</button>`);

  const ring = tabbableWithin(root);
  expect(ids(ring)).toEqual(["summary", "cancel", "save"]);

  const summary = root.querySelector<HTMLElement>("#summary")!;
  expect(nextTrapFocus(ring, summary, FWD)?.id).toBe("cancel");
});

test("an open details offers its content", () => {
  const root = laidOut(`
    <details open>
      <summary id="summary">More details</summary>
      <select id="classification"><option>x</option></select>
    </details>
    <button id="cancel">Cancel</button>`);

  expect(ids(tabbableWithin(root))).toEqual(["summary", "classification", "cancel"]);
});

test("a control inside a closed details' summary stays tabbable", () => {
  const root = laidOut(`
    <details>
      <summary id="summary">Hints <a id="help" href="#help">help</a></summary>
      <input id="hidden" />
    </details>`);

  expect(ids(tabbableWithin(root))).toEqual(["summary", "help"]);
});

test("only the details' own summary is exempt: a nested summary inside a closed details is hidden", () => {
  const root = laidOut(`
    <details>
      <summary id="outer">Outer</summary>
      <details open>
        <summary id="inner">Inner</summary>
        <input id="deep" />
      </details>
    </details>
    <button id="after">After</button>`);

  expect(ids(tabbableWithin(root))).toEqual(["outer", "after"]);
});

test("a second summary in a closed details is content, not the toggle", () => {
  const root = laidOut(`
    <details>
      <summary id="toggle">Toggle</summary>
      <summary id="stray">Stray</summary>
    </details>`);

  expect(ids(tabbableWithin(root))).toEqual(["toggle"]);
});
