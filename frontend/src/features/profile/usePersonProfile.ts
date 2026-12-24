import type { AxiosResponse } from "axios";
import { useCallback, useEffect, useRef, useState } from "react";

import { peopleApi } from "@/api/people";
import { isRequestTimeout } from "@/api/requestPolicy";
import { errorDetail } from "@/lib/errorDetail";
import { failureMessage } from "@/lib/readFailure";
import type { Collaborator, ProfilePage, ProfilePaper, PublicProfile } from "@/types/people";

export interface ListState<T> {
  items:       T[];
  count:       number | null;
  page:        number;
  hasMore:     boolean;
  loading:     boolean;
  loadingMore: boolean;
  /** With no items it is the first page that failed. */
  error:       string | null;
}

export interface PersonProfileModel {
  profile:       PublicProfile;
  research:      ListState<ProfilePaper>;
  advised:       ListState<ProfilePaper>;
  collaborators: ListState<Collaborator>;
}

export type ListKey = "research" | "advised" | "collaborators";

export type PersonProfileState =
  | { kind: "loading" }
  /** One answer for missing, hidden or a System Admin, never which. */
  | { kind: "not_found" }
  | { kind: "failed"; message: string; interrupted: boolean }
  | { kind: "ready"; model: PersonProfileModel };

function firstPage<T>(result: PromiseSettledResult<AxiosResponse<ProfilePage<T>>>): ListState<T> {
  if (result.status === "fulfilled") {
    const { results, next, count } = result.value.data;
    return { items: results, count: count ?? null, page: 1, hasMore: next !== null, loading: false, loadingMore: false, error: null };
  }
  return {
    items: [], count: null, page: 0, hasMore: false, loading: false, loadingMore: false,
    error: errorDetail(result.reason, "This couldn't load. Try again."),
  };
}

/** Keeps the old list if the reader paged further, is loading more, or the read failed (IR-1351). */
function quietlyRead<T>(list: ListState<T>, fresh: PromiseSettledResult<AxiosResponse<ProfilePage<T>>>): ListState<T> {
  if (list.page > 1 || list.loadingMore || fresh.status === "rejected") return list;
  return firstPage(fresh);
}

type IdList = ListState<{ id: number }>;
type ListPatch = (change: (list: IdList) => IdList) => void;

function loadMoreProfileList(id: number, key: ListKey, list: IdList, patch: ListPatch) {
  const page = list.page + 1;
  patch((value) => ({ ...value, loadingMore: true, error: null }));
  const fetch: Promise<AxiosResponse<ProfilePage<{ id: number }>>> = peopleApi[key](id, page);
  fetch.then(({ data }) => {
    patch((value) => {
      const seen = new Set(value.items.map((item) => item.id));
      return {
        items: [...value.items, ...data.results.filter((item) => !seen.has(item.id))],
        count: data.count ?? value.count, page, hasMore: data.next !== null, loading: false, loadingMore: false, error: null,
      };
    });
  }).catch((error: unknown) => {
    patch((value) => ({ ...value, loadingMore: false, error: errorDetail(error, "More didn't load. Try again.") }));
  });
}

const isNotFound = (error: unknown) =>
  (error as { response?: { status?: number } }).response?.status === 404;

/**
 * The person first, then each list's first page. A failed list keeps its place with its own retry.
 * Everything is fenced by the person asked for, so Profiles never mix.
 */
export function usePersonProfile(id: number) {
  const [state, setState] = useState<PersonProfileState>({ kind: "loading" });
  const [attempt, setAttempt] = useState(0);
  const generation = useRef(0);
  const latest = useRef(state);
  latest.current = state;

  useEffect(() => {
    const current = ++generation.current;
    setState({ kind: "loading" });
    Promise.allSettled([
      peopleApi.get(id),
      peopleApi.research(id, 1),
      peopleApi.advised(id, 1),
      peopleApi.collaborators(id, 1),
    ]).then(([person, research, advised, collaborators]) => {
      if (current !== generation.current) return;
      if (person.status === "rejected") {
        setState(isNotFound(person.reason)
          ? { kind: "not_found" }
          : {
              kind: "failed",
              interrupted: isRequestTimeout(person.reason),
              message: failureMessage(person.reason),
            });
        return;
      }
      setState({
        kind: "ready",
        model: {
          profile: person.value.data,
          research: firstPage(research),
          advised: firstPage(advised),
          collaborators: firstPage(collaborators),
        },
      });
    });
  }, [id, attempt]);

  const retry = useCallback(() => setAttempt((n) => n + 1), []);

  /** No loading state; a failed read keeps what is shown, and a person now gone reads as not found (IR-1351). */
  const refresh = useCallback(() => {
    if (latest.current.kind !== "ready") return;
    const current = generation.current;
    Promise.allSettled([
      peopleApi.get(id),
      peopleApi.research(id, 1),
      peopleApi.advised(id, 1),
      peopleApi.collaborators(id, 1),
    ]).then(([person, research, advised, collaborators]) => {
      if (current !== generation.current) return;
      if (person.status === "rejected") {
        if (isNotFound(person.reason)) setState({ kind: "not_found" });
        return;
      }
      setState((s) => (s.kind !== "ready" ? s : {
        kind: "ready",
        model: {
          profile: person.value.data,
          research: quietlyRead(s.model.research, research),
          advised: quietlyRead(s.model.advised, advised),
          collaborators: quietlyRead(s.model.collaborators, collaborators),
        },
      }));
    });
  }, [id]);

  const more = useCallback((key: ListKey) => {
    const now = latest.current;
    if (now.kind !== "ready") return;
    const current = generation.current;
    const list = now.model[key] as IdList;
    if (list.loadingMore) return;

    const patch: ListPatch = (change) =>
      setState((s) => (s.kind === "ready" && current === generation.current
        ? { kind: "ready", model: { ...s.model, [key]: change(s.model[key] as IdList) } as PersonProfileModel }
        : s));
    loadMoreProfileList(id, key, list, patch);
  }, [id]);

  return { state, retry, more, refresh };
}

/** Without requesting the public-profile header again. */
export function useOwnProfileLists(id: number | null) {
  const [lists, setLists] = useState(() => pendingLists());
  const generation = useRef(0);
  const latest = useRef(lists);
  latest.current = lists;

  useEffect(() => {
    const current = ++generation.current;
    if (id === null) {
      setLists(pendingLists(false));
      return () => { generation.current += 1; };
    }

    setLists(pendingLists());
    Promise.allSettled([
      peopleApi.research(id, 1),
      peopleApi.advised(id, 1),
      peopleApi.collaborators(id, 1),
    ]).then(([research, advised, collaborators]) => {
      if (current !== generation.current) return;
      setLists({
        research: firstPage(research),
        advised: firstPage(advised),
        collaborators: firstPage(collaborators),
      });
    });
    return () => { generation.current += 1; };
  }, [id]);

  const more = useCallback((key: ListKey) => {
    if (id === null) return;
    const now = latest.current;
    const list = now[key] as IdList;
    if (list.loadingMore) return;
    const current = generation.current;

    const patch: ListPatch = (change) =>
      setLists((state) => (current === generation.current
        ? { ...state, [key]: change(state[key] as IdList) }
        : state));
    loadMoreProfileList(id, key, list, patch);
  }, [id]);

  return { ...lists, onMore: more };
}

function pendingList<T>(): ListState<T> {
  return { items: [], count: null, page: 0, hasMore: false, loading: true, loadingMore: false, error: null };
}

function pendingLists(loading = true) {
  const list = <T,>() => loading ? pendingList<T>() : {
    items: [], count: null, page: 0, hasMore: false, loading: false, loadingMore: false, error: null,
  };
  return { research: list<ProfilePaper>(), advised: list<ProfilePaper>(), collaborators: list<Collaborator>() };
}
