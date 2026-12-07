import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { accountsApi } from "@/api/accounts";
import { peopleApi, type PeopleSearchParams } from "@/api/people";
import { FOCUS_RING } from "@/components/ui/interaction";
import { personPath } from "@/lib/access";
import { cn } from "@/lib/utils";
import type { PeopleSearchPage, PeopleSearchResult } from "@/types/people";
import { PersonAvatar } from "@/features/profile/PersonAvatar";
import { affiliationOf, displayName, initialsOf } from "@/features/profile/names";

interface DiscoverPeopleResultsProps {
  query: string;
}

const ROLE_OPTIONS = ["Student", "Adviser", "Faculty", "ITSO", "IERC", "KTTO", "RDCO"];

/**
 * Each filter's width from `sm` up (IR-1313). A native select with no width is
 * as wide as its longest current option, so College grew when its list arrived
 * and Department resized on every College choice, moving Role along. Each is
 * sized to show the longest name it can hold in full (accounts migration 0003;
 * the Full Text Rule), measured in Chromium: "College of Management, Business &
 * Accountancy" needs 400px, "English & Applied Linguistics" 249px, "All roles"
 * 103px (Role keeps its old 9rem). Below `sm` each fills the row, as before.
 */
const PEOPLE_FILTER_WIDTHS = {
  college:    "sm:w-[26rem]",
  department: "sm:w-64",
  role:       "sm:w-36",
} as const;
const FILTER_BOX = "h-11 w-full rounded-control border border-field bg-surface px-3 text-body";
const PEOPLE_PAGE_SIZE = 20;

function hasNamedOptions(value: unknown): value is { results: { id: number; name: string }[] } {
  return typeof value === "object" && value !== null
    && "results" in value && Array.isArray(value.results)
    && value.results.every((option: unknown) => typeof option === "object" && option !== null
      && "id" in option && typeof option.id === "number"
      && "name" in option && typeof option.name === "string");
}

/** The chosen option's name, for the box's hover title (a phone's row can be narrower than a long name). */
function nameOf(options: { id: number; name: string }[], value: string, all: string) {
  return options.find((option) => String(option.id) === value)?.name ?? all;
}

function isPeopleSearchResult(value: unknown): value is PeopleSearchResult {
  if (typeof value !== "object" || value === null) return false;
  const person = value as Record<string, unknown>;
  return typeof person.id === "number"
    && typeof person.first_name === "string"
    && typeof person.middle_initial === "string"
    && typeof person.last_name === "string"
    && typeof person.role_label === "string"
    && typeof person.college_name === "string"
    && typeof person.department_name === "string"
    && typeof person.course_name === "string"
    && (typeof person.photo_url === "string" || person.photo_url === null)
    && typeof person.published_paper_count === "number"
    && Number.isFinite(person.published_paper_count)
    && person.published_paper_count >= 0;
}

function isPeopleSearchPage(value: unknown): value is PeopleSearchPage {
  if (typeof value !== "object" || value === null) return false;
  const page = value as Record<string, unknown>;
  return typeof page.count === "number" && Number.isFinite(page.count) && page.count >= 0
    && Array.isArray(page.results) && page.results.every(isPeopleSearchResult);
}

function PersonResult({ person }: { person: PeopleSearchResult }) {
  const name = displayName(person);
  const affiliation = affiliationOf(person);
  const paperLabel = `${person.published_paper_count} published paper${person.published_paper_count === 1 ? "" : "s"}`;

  return (
    <article className="flex min-w-0 items-center gap-3 rounded-card border border-divider/70 bg-surface p-3 sm:p-4">
      <PersonAvatar photoUrl={person.photo_url} initials={initialsOf(person)} alt={name} size="sm" />
      <div className="min-w-0 flex-1">
        <Link to={personPath(person.id)} className={cn("font-semibold text-ink underline-offset-2 hover:text-accent hover:underline", FOCUS_RING)}>
          {name}
        </Link>
        {affiliation && <p className="mt-0.5 break-words text-small text-ink-quiet">{affiliation}</p>}
        <p className="mt-0.5 text-small text-ink-quiet">{person.role_label} · {paperLabel}</p>
      </div>
    </article>
  );
}

/**
 * Matching public people, as a filtered directory. It is Discover's People tab
 * and nowhere else: a search on the Papers tab never shows people (IR-1082).
 */
export function DiscoverPeopleResults({ query }: DiscoverPeopleResultsProps) {
  const [college, setCollege] = useState("");
  const [department, setDepartment] = useState("");
  const [role, setRole] = useState("");
  const [colleges, setColleges] = useState<{ id: number; name: string }[]>([]);
  const [departments, setDepartments] = useState<{ id: number; name: string }[]>([]);
  const [collegeFailure, setCollegeFailure] = useState(false);
  const [departmentFailure, setDepartmentFailure] = useState(false);
  const [results, setResults] = useState<PeopleSearchResult[]>([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const activeSearch = useRef("");
  const [retry, setRetry] = useState(0);
  const [loading, setLoading] = useState(false);
  const [failure, setFailure] = useState(false);
  const searchKey = JSON.stringify([query.trim(), college, department, role]);
  const requestedPage = activeSearch.current === searchKey ? page : 1;

  useEffect(() => {
    let current = true;
    accountsApi.colleges().then(({ data }) => {
      if (!current) return;
      if (!hasNamedOptions(data)) {
        setColleges([]);
        setCollegeFailure(true);
        return;
      }
      setCollegeFailure(false);
      setColleges(data.results.map(({ id, name }) => ({ id, name })));
    }).catch(() => { if (current) { setColleges([]); setCollegeFailure(true); } });
    return () => { current = false; };
  }, []);

  useEffect(() => {
    let current = true;
    if (!college) {
      setDepartments([]);
      setDepartmentFailure(false);
      return () => { current = false; };
    }
    accountsApi.departments(Number(college)).then(({ data }) => {
      if (!current) return;
      if (!hasNamedOptions(data)) {
        setDepartments([]);
        setDepartmentFailure(true);
        return;
      }
      setDepartmentFailure(false);
      setDepartments(data.results.map(({ id, name }) => ({ id, name })));
    }).catch(() => { if (current) { setDepartments([]); setDepartmentFailure(true); } });
    return () => { current = false; };
  }, [college]);

  useEffect(() => {
    const trimmedQuery = query.trim();

    let current = true;
    const params: PeopleSearchParams = {
      q: trimmedQuery || undefined,
      page: requestedPage,
      page_size: PEOPLE_PAGE_SIZE,
      college: college ? Number(college) : undefined,
      department: department ? Number(department) : undefined,
      role: role || undefined,
    };
    if (activeSearch.current !== searchKey) {
      activeSearch.current = searchKey;
      setPage(1);
      setResults([]);
      setCount(0);
      if (page !== 1) return;
    }
    setLoading(true);
    setFailure(false);
    peopleApi.search(params).then(({ data }) => {
      if (!current) return;
      if (!isPeopleSearchPage(data)) throw new Error("Unexpected people search response");
      setResults((previous) => requestedPage === 1 ? data.results : [...previous, ...data.results]);
      setCount(data.count);
    }).catch(() => {
      if (!current) return;
      setFailure(true);
    }).finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [query, college, department, role, page, retry, searchKey, requestedPage]);

  const nextPage = requestedPage * PEOPLE_PAGE_SIZE < count;
  return (
    <section aria-labelledby="discover-people-heading" className="mt-5">
      <div className="mb-4 flex flex-wrap gap-3">
        <label className={cn("grid w-full gap-1 text-small font-medium text-ink-quiet", PEOPLE_FILTER_WIDTHS.college)}>
          College
          <select value={college} onChange={(event) => { setCollege(event.target.value); setDepartment(""); }} title={nameOf(colleges, college, "All colleges")} className={FILTER_BOX}>
            <option value="">All colleges</option>
            {colleges.map((option) => <option key={option.id} value={option.id}>{option.name}</option>)}
          </select>
        </label>
        <label className={cn("grid w-full gap-1 text-small font-medium text-ink-quiet", PEOPLE_FILTER_WIDTHS.department)}>
          Department
          <select value={department} onChange={(event) => setDepartment(event.target.value)} disabled={!college} title={nameOf(departments, department, "All departments")} className={cn(FILTER_BOX, "disabled:bg-disabled-surface")}>
            <option value="">All departments</option>
            {departments.map((option) => <option key={option.id} value={option.id}>{option.name}</option>)}
          </select>
        </label>
        <label className={cn("grid w-full gap-1 text-small font-medium text-ink-quiet", PEOPLE_FILTER_WIDTHS.role)}>
          Role
          <select value={role} onChange={(event) => setRole(event.target.value)} className={FILTER_BOX}>
            <option value="">All roles</option>
            {ROLE_OPTIONS.map((option) => <option key={option} value={option}>{option}</option>)}
          </select>
        </label>
      </div>
      {(collegeFailure || (college && departmentFailure)) && <p role="alert" className="mb-3 text-small text-ink-quiet">Some people filters couldn’t be loaded.</p>}
      <h2 id="discover-people-heading" className="sr-only">People</h2>
      {failure ? <div role="alert" className="text-body text-ink-quiet"><p>We couldn’t load people.</p><button type="button" onClick={() => setRetry((value) => value + 1)} className={cn("mt-2 text-small font-semibold text-accent underline-offset-2 hover:underline", FOCUS_RING)}>Try again</button></div>
        : loading && results.length === 0 ? <p role="status" className="text-body text-ink-quiet">Searching people…</p>
          : results.length === 0 ? <p className="text-body text-ink-quiet">No people match this search.</p>
            : <>
              <p className="mb-3 text-small text-ink-quiet">{count} {count === 1 ? "person" : "people"}</p>
              <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
                {results.map((person) => <PersonResult key={person.id} person={person} />)}
              </div>
              {(nextPage || failure) && <button type="button" onClick={() => failure ? setRetry((value) => value + 1) : setPage((value) => value + 1)} className={cn("mt-6 rounded-control border border-field bg-surface px-4 py-2 text-small font-semibold text-ink hover:border-action-line hover:text-accent", FOCUS_RING)}>{failure ? "Try again" : "Load more people"}</button>}
            </>}
    </section>
  );
}
