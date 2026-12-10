import { useState, useEffect, useId, useRef, useCallback, type ReactNode } from "react";
import { Link, useLocation } from "react-router-dom";
import { authApi } from "@/api/auth";
import { accountsApi } from "@/api/accounts";
import { AuthAlert } from "@/components/auth/AuthAlert";
import { EntryErrorDialog, type EntryError } from "@/components/auth/EntryErrorDialog";
import { EntryFrame } from "@/components/auth/EntryFrame";
import { EntrySteps, type EntryStep } from "@/components/auth/EntrySteps";
import { Button, ButtonLink, Input, PasswordStrengthMeter, Select } from "@/components/ui";
import { PASSWORD_MIN_LENGTH, passwordLengthError } from "@/lib/passwordPolicy";
import { FOCUS_RING } from "@/components/ui/interaction";
import { errorDetail } from "@/lib/errorDetail";
import { cn } from "@/lib/utils";
import { noticeApi, staleNoticeFrom } from "@/api/notice";
import type { DataNotice } from "@/types/notice";
import {
  NO_ANSWERS,
  NoticeAnswerFields,
 
  missingAnswers,
  type NoticeAnswerErrors,
  type NoticeAnswers,
} from "./notice/NoticeAnswerFields";
import { NoticeText } from "./notice/NoticeText";
import { SELECTED } from "@/components/ui/highlightRoles";

// ── Types ──────────────────────────────────────────────────────────────────
type Role = "Student" | "Adviser";

interface College    { id: number; name: string; code: string; }
interface Department { id: number; name: string; college: number; }
interface Course     { id: number; name: string; department: number; }

interface FormState {
  first_name:     string;
  last_name:      string;
  email:          string;
  password:       string;
  password2:      string;
  college_id:     string;
  course_id:      string;
  dept_id:        string;
}

type FieldName   = keyof FormState;
type FieldErrors = Partial<Record<FieldName, string>>;

const EMPTY: FormState = {
  first_name: "", last_name: "",
  email: "",
  password: "", password2: "",
  college_id: "", course_id: "", dept_id: "",
};

/** The three steps, in order, and the fields each one owns (IR-704). */
const STEPS: { name: string; shortName?: string; fields: FieldName[] }[] = [
  { name: "Identity",             fields: ["first_name", "last_name", "email"] },
  { name: "Affiliation",          fields: ["college_id", "course_id", "dept_id"] },
  { name: "Security & agreement", shortName: "Security", fields: ["password", "password2"] },
];
const LAST_STEP = STEPS.length - 1;

/**
 * The register serializer's error keys, onto the fields they mean (IR-540). Two
 * are named differently on the server; `agree_dpa` and `ai_consent` belong to
 * the notice's two answers (IR-790) and `role_name` to the role group (IR-708). Anything else --
 * `non_field_errors`, `detail` -- is shown as an alert, because no field here
 * can own it.
 */
const SERVER_FIELD: Record<string, FieldName> = {
  email:            "email",
  first_name:       "first_name",
  last_name:        "last_name",
  password:         "password",
  confirm_password: "password2",
  college_id:       "college_id",
  course_id:        "course_id",
  department_id:    "dept_id",
};

/** A reply with nothing to say about the fields: none came, or the server failed. */
const UNREACHABLE: EntryError = {
  title: "IRIS can't be reached right now",
  body:  "This is a connection or server problem, not a problem with what you typed. Try again shortly.",
};

const firstMessage = (val: unknown) => (Array.isArray(val) ? String(val[0]) : String(val));

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function responseResults<T>(response: unknown, isItem: (value: unknown) => value is T): T[] {
  const data = isObject(response) ? response.data : null;
  const results = isObject(data) ? data.results : null;
  if (!Array.isArray(results) || !results.every(isItem)) throw new Error("Invalid registration reference data.");
  return results;
}

function isCollege(value: unknown): value is College {
  return isObject(value) && typeof value.id === "number" && typeof value.name === "string" && typeof value.code === "string";
}

function isDepartment(value: unknown): value is Department {
  return isObject(value) && typeof value.id === "number" && typeof value.name === "string" && typeof value.college === "number";
}

function isCourse(value: unknown): value is Course {
  return isObject(value) && typeof value.id === "number" && typeof value.name === "string" && typeof value.department === "number";
}

function isCurrentNotice(value: unknown): value is DataNotice {
  return isObject(value) && typeof value.version === "number" && typeof value.text === "string" &&
    typeof value.published_at === "string";
}

/** Every message on a field, so a password refused for two reasons says both (IR-647). */
const allMessages = (val: unknown) => (Array.isArray(val) ? val.map(String).join(" ") : String(val));

/** "Adviser", not "Faculty / Adviser": the role's name, not a job title (CONTEXT.md). */
const ROLES: Role[] = ["Student", "Adviser"];

const LEDE = {
  headline: <>Begin with your <span className="text-accent">research identity.</span></>,
  sentence: "Register once with your institutional email. You verify the address, then an administrator reviews the role you ask for.",
};

// ── Validation ─────────────────────────────────────────────────────────────
function validateAll(f: FormState, role: Role, emailDomains: string[] | null): FieldErrors {
  const e: FieldErrors = {};

  for (const [field, label] of [["first_name", "First name"], ["last_name", "Last name"]] as const) {
    const name = f[field].trim();
    if (!name) e[field] = `${label} is required.`;
    else if (!/\p{L}/u.test(name) || !/^[\p{L}\p{M} \u0027\u2019\u002D\u2010\u2011]+$/u.test(name))
      e[field] = `${label} must contain letters and may include spaces, apostrophes or hyphens.`;
    else if ([...name].length > 100) e[field] = `${label} must be 100 characters or fewer.`;
  }

  if (!f.email.trim())      e.email = "Email is required.";
  else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(f.email))
    e.email = "Enter a valid email address.";
  else if (emailDomains?.length) {
    const normalizedEmail = f.email.trim();
    const domain = normalizedEmail.slice(normalizedEmail.lastIndexOf("@") + 1).toLowerCase();
    if (!emailDomains.includes(domain)) e.email = emailDomainMessage(emailDomains);
  }

  if (!f.password)          e.password = "Password is required.";
  else if (passwordLengthError(f.password))
    e.password = passwordLengthError(f.password);

  if (!f.password2)         e.password2 = "Please confirm your password.";
  else if (f.password2 !== f.password)
    e.password2 = "Passwords do not match.";

  if (!f.college_id)        e.college_id = "Please select your college.";

  if (role === "Student" && !f.course_id)
    e.course_id = "Please select your program.";
  if (role === "Adviser" && !f.dept_id)
    e.dept_id = "Please select your department.";

  return e;
}

function validateLive(f: FormState, role: Role, emailDomains: string[] | null): FieldErrors {
  const e = validateAll(f, role, emailDomains);
  if (!f.password2) delete e.password2;
  return e;
}

function emailDomainMessage(domains: string[]) {
  return `Use your institutional email address, ending in ${domains.map((domain) => `@${domain}`).join(" or ")}.`;
}

/** Only the errors on one step's fields. */
function stepErrors(all: FieldErrors, step: number): FieldErrors {
  const e: FieldErrors = {};
  for (const name of STEPS[step].fields) if (all[name]) e[name] = all[name];
  return e;
}

const hasAny = (e: FieldErrors) => Object.values(e).some(Boolean);

/** A copy without the program and department, which a college or role change voids. */
function withoutAffiliation<T extends Partial<Record<FieldName, unknown>>>(map: T): T {
  const n = { ...map };
  delete n.course_id;
  delete n.dept_id;
  return n;
}

// ── Component ──────────────────────────────────────────────────────────────
export default function SignupPage() {

  const [role, setRole]             = useState<Role>("Student");
  const [form, setForm]             = useState<FormState>(EMPTY);
  const [step, setStep]             = useState(0);
  const [errors, setErrors]         = useState<FieldErrors>({});
  const [touched, setTouched]       = useState<Partial<Record<FieldName, boolean>>>({});
  // The server's current notice and the two answers it asks for (ADR-054, IR-790).
  const [notice, setNotice]         = useState<DataNotice | null>(null);
  const [answers, setAnswers]       = useState<NoticeAnswers>(NO_ANSWERS);
  const [answerErrors, setAnswerErrors] = useState<NoticeAnswerErrors>({});
  // Why the last Register failed, said in a dialog in front of the form so
  // nothing inside the form moves (IR-1303).
  const [formAlert, setFormAlert]   = useState<EntryError | null>(null);
  const formRef = useRef<HTMLFormElement>(null);
  // The server's refusals, kept apart from the screen's own checks (IR-708): a
  // blur re-runs those, and must not erase a message only the server can give.
  // Each one stays on its field, and keeps its step open, until that field changes.
  const [serverErrors, setServerErrors] = useState<FieldErrors>({});
  // The role is a radio group, not a FormState field, so its refusal is kept
  // here; it belongs to Identity and stays until the role changes.
  const [roleRefusal, setRoleRefusal] = useState<string>();
  const roleRefusalId = useId();
  // Set when the role changes after an affiliation was chosen, and said on
  // Affiliation until the new program or department is picked (IR-704 story 28).
  const [roleChangedTo, setRoleChangedTo] = useState<Role | null>(null);
  const [noticeOpen, setNoticeOpen] = useState(false);
  const noticeTriggerId = useId();
  const noticeId        = useId();
  const nextStepsId     = useId();
  const summaryId       = useId();
  const { pathname }    = useLocation();
  // Set once the account exists: the screen then confirms in place instead of
  // leaving on a toast (IR-540), naming the address exactly as it was entered.
  const [registered, setRegistered] = useState<{ email: string; role: Role } | null>(null);
  const confirmationRef = useRef<HTMLHeadingElement>(null);
  const stepHeadingRef  = useRef<HTMLHeadingElement>(null);
  // Focus follows a step change, never the first render: arriving on the page
  // must not pull focus past the masthead.
  const stepChanged = useRef(false);
  const focusInvalid = useRef(false);

  const [submitting, setSubmitting] = useState(false);
  const [showPassword, setShowPassword]   = useState(false);
  const [showPassword2, setShowPassword2] = useState(false);

  const [colleges,   setColleges]   = useState<College[]>([]);
  const [allDepts,   setAllDepts]   = useState<Department[]>([]);
  const [allCourses, setAllCourses] = useState<Course[]>([]);
  const [loadingRef, setLoadingRef] = useState(true);
  const [loadFailed, setLoadFailed] = useState(false);
  const [emailDomains, setEmailDomains] = useState<string[] | null>(null);

  // A failure is said inside the form, with a retry that keeps what was typed
  // (IR-540), in place of a toast that left three empty selects behind it.
  const loadOptions = useCallback(() => {
    setLoadingRef(true);
    setLoadFailed(false);
    const references = Promise.all([
      accountsApi.colleges(),
      accountsApi.departments(),
      accountsApi.courses(),
      noticeApi.current(),
    ]).then(([colRes, deptRes, courseRes, noticeRes]) => {
      if (!isCurrentNotice(noticeRes.data)) throw new Error("Invalid current data notice.");
      setColleges(responseResults(colRes, isCollege));
      setAllDepts(responseResults(deptRes, isDepartment));
      setAllCourses(responseResults(courseRes, isCourse));
      setNotice(noticeRes.data);
    });
    const policy = authApi.registrationPolicy().then((policyRes) => {
      const domains = policyRes.data?.email_domains;
      if (!Array.isArray(domains) || domains.some((domain) => typeof domain !== "string")) {
        throw new Error("Invalid registration email policy.");
      }
      setEmailDomains(domains);
    });
    Promise.all([references, policy]).catch(() => {
      setLoadFailed(true);
    }).finally(() => setLoadingRef(false));
  }, []);

  useEffect(loadOptions, [loadOptions]);
  // The form a screen-reader user was in has just gone, so their focus goes
  // to what replaced it.
  useEffect(() => {
    if (registered) confirmationRef.current?.focus();
  }, [registered]);
  useEffect(() => {
    if (stepChanged.current) stepHeadingRef.current?.focus();
  }, [step]);
  useEffect(() => {
    if (focusInvalid.current) {
      focusInvalid.current = false;
      document.querySelector<HTMLElement>('form [aria-invalid="true"]')?.focus();
    }
  }, [errors, serverErrors, step]);

  const goTo = (next: number) => {
    stepChanged.current = true;
    setStep(next);
  };

  // Completion is derived from the answers every render, never stored, so a
  // change that invalidates a step reopens it at once (IR-704).
  const allErrors = validateAll(form, role, emailDomains);
  const answered = answers.agree && answers.ai !== null;
  const complete = STEPS.map((_, i) =>
    !hasAny(stepErrors(allErrors, i)) && (i !== LAST_STEP || answered),
  );
  // A server refusal reopens only its own step (IR-708): the steps after it
  // were answered and checked, so they stay completed and reachable.
  const refused = STEPS.map((_, i) => hasAny(stepErrors(serverErrors, i)) || (i === 0 && !!roleRefusal));

  const collegeNum = Number(form.college_id);
  const filteredDepts = allDepts.filter((d) => d.college === collegeNum);
  const deptIdsForCollege = new Set(filteredDepts.map((d) => d.id));
  const filteredCourses   = allCourses.filter((c) => deptIdsForCollege.has(c.department));

  const deptMap = new Map(allDepts.map((d) => [d.id, d]));
  const courseGroups: { deptName: string; courses: Course[] }[] = [];
  const seenDepts = new Set<number>();
  for (const c of filteredCourses) {
    if (!seenDepts.has(c.department)) {
      seenDepts.add(c.department);
      courseGroups.push({
        deptName: deptMap.get(c.department)?.name ?? `Dept ${c.department}`,
        courses:  filteredCourses.filter((x) => x.department === c.department),
      });
    }
  }

  const handleChange = (name: FieldName, value: string) => {
    const next = { ...form, [name]: value };
    if (name === "college_id") { next.course_id = ""; next.dept_id = ""; }
    if ((name === "course_id" || name === "dept_id") && value) setRoleChangedTo(null);
    setServerErrors((prev) => {
      const n = name === "college_id" ? withoutAffiliation(prev) : { ...prev };
      delete n[name];
      return n;
    });
    setForm(next);
    setTouched((prev) => ({ ...prev, [name]: true }));
    const liveErrs = validateLive(next, role, emailDomains);
    const patch: FieldErrors = { [name]: liveErrs[name] };
    if (name === "password" && next.password2) patch.password2 = liveErrs.password2;
    setErrors((prev) => ({ ...prev, ...patch }));
  };

  const handleBlur = (name: FieldName) => {
    setTouched((prev) => ({ ...prev, [name]: true }));
    const errs = validateAll(form, role, emailDomains);
    setErrors((prev) => ({ ...prev, [name]: errs[name] }));
  };

  /** Shows one step's errors, as Continue and Register do. */
  const revealStep = (i: number, errs: FieldErrors) => {
    const fields = STEPS[i].fields;
    setTouched((prev) => ({ ...prev, ...Object.fromEntries(fields.map((k) => [k, true])) }));
    setErrors((prev) => ({ ...prev, ...Object.fromEntries(fields.map((k) => [k, errs[k]])) }));
  };

  /** Continue checks the step on screen and nothing after it (IR-704 story 18). */
  const handleContinue = () => {
    if (step === 0 && emailDomains === null) return;
    const errs = validateAll(form, role, emailDomains);
    revealStep(step, errs);
    if (hasAny(stepErrors(errs, step)) || refused[step]) {
      focusInvalid.current = true;
      return;
    }
    goTo(step + 1);
  };

  const handleRegister = async () => {
    const errs = validateAll(form, role, emailDomains);
    // The notice's answers are checked with the fields, not after them, so one
    // press of Register shows everything that is missing at once (IR-540).
    setAnswerErrors(missingAnswers(answers));
    revealStep(LAST_STEP, errs);
    // The tabs never reach Security past an incomplete step, so this is a
    // guard: whatever got here, an incomplete form is never sent, and the
    // registrant is taken to the earliest step that needs them.
    // A refusal not yet answered by a change counts too: the same request
    // would only be refused again.
    const earliest = STEPS.findIndex((_, i) => hasAny(stepErrors(errs, i)) || refused[i]);
    if (earliest !== -1 && earliest < LAST_STEP) {
      revealStep(earliest, errs);
      focusInvalid.current = true;
      goTo(earliest);
      return;
    }
    if (earliest !== -1 || !answered || !notice) {
      focusInvalid.current = true;
      return;
    }

    setFormAlert(null);
    setSubmitting(true);
    try {
      await authApi.register({
        email:            form.email.trim(),
        first_name:       form.first_name.trim(),
        last_name:        form.last_name.trim(),
        password:         form.password,
        confirm_password: form.password2,
        // The notice the registrant was shown, and both answers (ADR-054, IR-790).
        agree_dpa:        true,
        ai_consent:       answers.ai === true,
        notice_version:   notice.version,
        role_name:        role,
        ...(role === "Student"
          ? { course_id: Number(form.course_id) }
          : { college_id: Number(form.college_id), department_id: Number(form.dept_id) }),
      });
      setRegistered({ email: form.email.trim(), role });
    } catch (err: unknown) {
      const response = (err as { response?: { status?: number; data?: unknown } }).response;
      const data = response?.data;
      if (!response || (response.status ?? 0) >= 500 || !data || typeof data !== "object") {
        setFormAlert(UNREACHABLE);
        return;
      }
      // A newer notice was published while the form was open: show it, and ask
      // for both answers again, since they were given to the older one.
      const newer = staleNoticeFrom(err);
      if (newer) {
        setNotice(newer);
        setAnswers(NO_ANSWERS);
        setNoticeOpen(true);
        setFormAlert({ title: "The data notice changed", body: "A newer notice was published while you were registering. Read it, then answer again." });
        return;
      }
      if (response.status === 429) {
        setFormAlert({ title: "Registration failed", body: errorDetail(err, "") });
        return;
      }
      const onFields: FieldErrors = {};
      const elsewhere: string[] = [];
      let onRole: string | undefined;
      for (const [key, val] of Object.entries(data as Record<string, unknown>)) {
        if (key === "agree_dpa") setAnswerErrors((prev) => ({ ...prev, agree: firstMessage(val) }));
        else if (key === "ai_consent") setAnswerErrors((prev) => ({ ...prev, ai: firstMessage(val) }));
        else if (key === "role_name") onRole = allMessages(val);
        else if (SERVER_FIELD[key]) onFields[SERVER_FIELD[key]] = allMessages(val);
        else elsewhere.push(firstMessage(val));
      }
      setServerErrors(onFields);
      setRoleRefusal(onRole);
      // The registrant goes to the earliest step a refusal names (IR-708);
      // every answer is kept, and the steps after it stay completed.
      const earliestRefused = onRole
        ? 0
        : STEPS.findIndex((s) => s.fields.some((name) => onFields[name]));
      const returned = earliestRefused !== -1 && earliestRefused < LAST_STEP;
      // Anything no field owns is said with the rest, in the dialog.
      const unowned = elsewhere.join(" ");
      if (returned) {
        goTo(earliestRefused);
        setFormAlert({
          title: `We brought you back to ${STEPS[earliestRefused].name}`,
          body: `IRIS couldn't register you with what's marked on this step. Change it and register again; everything else you entered is kept.${unowned ? ` ${unowned}` : ""}`,
        });
      } else if (unowned) {
        setFormAlert({ title: "Registration failed", body: unowned });
      }
      // With no dialog, focus goes straight to the first refused field; with
      // one, it goes there when the dialog closes, or the page would pull
      // focus out of the dialog as it opened.
      focusInvalid.current = !returned && !unowned && Object.keys(onFields).length > 0;
    } finally {
      setSubmitting(false);
    }
  };

  /**
   * Closes the failure's dialog and starts the registrant where the answer is
   * needed: the chosen role when the role was refused (it comes first on
   * Identity and has no invalid state of its own), else the first field marked
   * wrong, else the step's forward action. It runs after the dialog's own focus
   * restore, which has nothing to go back to: Register was disabled while the
   * request was in flight.
   */
  const closeFormAlert = () => {
    setFormAlert(null);
    globalThis.setTimeout(() => {
      const form = formRef.current;
      const target =
        (roleRefusal ? form?.querySelector<HTMLElement>('input[name="register-role"]:checked') : null) ??
        form?.querySelector<HTMLElement>('[aria-invalid="true"]') ??
        form?.querySelector<HTMLElement>('button[type="submit"]');
      target?.focus();
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (step < LAST_STEP) handleContinue();
    else void handleRegister();
  };

  const switchRole = (r: Role) => {
    if (form.college_id || form.course_id || form.dept_id) setRoleChangedTo(r);
    setRole(r);
    setForm((prev) => ({ ...prev, course_id: "", dept_id: "" }));
    setRoleRefusal(undefined);
    setServerErrors(withoutAffiliation);
    setErrors(withoutAffiliation);
    setTouched(withoutAffiliation);
  };

  // An error shows once its field has been touched, as before IR-539; the
  // primitives then make it the field's description and mark it invalid. A
  // server refusal shows until the field changes (IR-708).
  const field = (name: FieldName) => ({
    value:    form[name],
    onChange: (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
      handleChange(name, e.target.value),
    onBlur:   () => handleBlur(name),
    error:    serverErrors[name] ?? (touched[name] && errors[name] ? errors[name] : undefined),
    size:     "lg" as const,
    // A message appearing under a field must not move the step (IR-1303).
    reserveErrorSpace: true,
  });

  // Feedback in words, with the check as decoration (IR-539): the hint says
  // the same thing whether or not its colour or its glyph is seen.
  const passwordHint = form.password.length >= PASSWORD_MIN_LENGTH
    ? <><i className="fas fa-check mr-1.5" aria-hidden />At least {PASSWORD_MIN_LENGTH} characters</>
    : `At least ${PASSWORD_MIN_LENGTH} characters`;
  const password2Hint = form.password2 && form.password2 === form.password
    ? <><i className="fas fa-check mr-1.5" aria-hidden />Passwords match</>
    : undefined;

  if (registered) {
    return (
      <EntryFrame
        lede={LEDE}
        wide
        tabs={<EntrySteps steps={STEPS.map(({ name, shortName }) => ({ name, shortName, state: "completed" }))} />}
      >
        <div>
          <h2
            ref={confirmationRef}
            tabIndex={-1}
            className="text-balance font-display text-display font-semibold text-ink outline-none"
          >
            Check your email
          </h2>
          <p className="mt-3 text-pretty text-body text-ink-quiet">
            Your account was created. We sent a verification link to{" "}
            <strong className="font-semibold text-ink">{registered.email}</strong>.
          </p>
          <p id={nextStepsId} className="mt-section text-small font-semibold text-ink-quiet">What happens next</p>
          <ol aria-labelledby={nextStepsId} className="mt-1 list-decimal space-y-2 pl-5 text-body text-ink-quiet">
            <li>Open the link in that email to verify your address.</li>
            <li>
              An administrator reviews your request to join as {registered.role === "Adviser" ? "an Adviser" : "a Student"}, and
              emails you when they decide.
            </li>
          </ol>
          {/* Sign in works before RDCO decides: it opens the pending screen (IR-537). */}
          <p className="mt-section text-pretty text-body text-ink-quiet">
            You can sign in once it is verified. Signing in shows that your request is waiting.
          </p>
          {/* ADR-045 §7: a lost or expired link never means registering again (IR-643). */}
          <p className="mt-section text-pretty text-body text-ink-quiet">
            No email after a few minutes? Check spam, or{" "}
            <Link
              to="/verify-email/resend"
              state={{ email: registered.email }}
              className="font-semibold text-accent hover:underline"
            >
              resend verification email
            </Link>
            .
          </p>
          {/* Not "contact RDCO": an email is read-only to every IRIS screen,
              RDCO's included, so the only fix IRIS offers is a fresh registration.
              An unverified account is deleted after UNVERIFIED_REGISTRATION_DAYS
              (30), and registering again on its address replaces it (IR-705). */}
          <p className="mt-section text-pretty text-small text-ink-quiet">
            If that address is wrong, register again with the right one. An account that is never verified is
            deleted after 30 days.
          </p>
          <ButtonLink to="/login" size="full" className="mt-section-lg">
            Go to sign in
          </ButtonLink>
        </div>
      </EntryFrame>
    );
  }

  // A step counts as completed only when every step before it is too: a later
  // step finished earlier cannot be reached past one an answer has reopened
  // (IR-704 story 17).
  const tabs: EntryStep[] = STEPS.map(({ name, shortName }, i) => ({
    name,
    shortName,
    state: i === step
      ? "current"
      : complete.slice(0, i + 1).every(Boolean) && !refused[i] ? "completed" : "not-started",
  }));

  const roleArticle = role === "Adviser" ? "an Adviser" : "a Student";
  const fullName = [form.first_name.trim(), form.last_name.trim()]
    .filter(Boolean).join(" ");

  // What sits under the step heading in the left column, beside the fields.
  const aside: ReactNode = [
    <>Use the email your institution gave you. We send a verification link to it.</>,
    <>
      Registering as <strong className="font-semibold text-ink">{roleArticle}</strong>
      {fullName && <>: {fullName}</>}{form.email.trim() && <>, {form.email.trim()}</>}.
    </>,
    null,
  ][step];

  // Step 3's summary (IR-708): what will be sent, minus the passwords, each
  // line with a way back to the step that asked for it. Names, not ids.
  const affiliationName = role === "Student"
    ? allCourses.find((c) => String(c.id) === form.course_id)?.name
    : allDepts.find((d) => String(d.id) === form.dept_id)?.name;
  const summary: { term: string; value: string; owner: number }[] = [
    { term: "Role",    value: role,            owner: 0 },
    { term: "Name",    value: fullName,        owner: 0 },
    { term: "Email",   value: form.email.trim(), owner: 0 },
    { term: "College", value: colleges.find((c) => String(c.id) === form.college_id)?.name ?? "", owner: 1 },
    { term: role === "Student" ? "Program" : "Department", value: affiliationName ?? "", owner: 1 },
  ];

  return (
    <EntryFrame
      lede={LEDE}
      wide
      tabs={<EntrySteps steps={tabs} onSelect={goTo} />}
    >
      <EntryErrorDialog error={formAlert} onClose={closeFormAlert} />
      <form ref={formRef} onSubmit={handleSubmit} noValidate className="grid gap-section lg:grid-cols-5 lg:gap-12">
        <div className="lg:col-span-2">
          <h2 className="text-balance font-display text-display font-semibold text-ink">
            Create an Account
          </h2>
          {/* The index tabs above already show the steps (audit US-08), so this
              line is not drawn. It stays as the heading focus moves to on each
              step, so a screen reader still hears where it is. */}
          <h3
            ref={stepHeadingRef}
            tabIndex={-1}
            className="sr-only"
          >
            Step {step + 1} of {STEPS.length} · {STEPS[step].name}
          </h3>
          {aside && (
            <p className="mt-section border-t border-divider pt-section text-body text-ink-quiet">
              {aside}
            </p>
          )}
          {step === LAST_STEP && (
            <section aria-labelledby={summaryId} className="mt-section border-t border-divider pt-section">
              <h4 id={summaryId} className="text-small font-semibold text-ink">Check your details</h4>
              <dl className="mt-2 divide-y divide-divider">
                {summary.map(({ term, value, owner }) => (
                  // dt and dd sit directly in the div, as a dl group must; the
                  // Change link rides in the dd beside the value it changes.
                  <div key={term} className="py-1">
                    <dt className="text-label font-semibold text-ink-quiet">{term}</dt>
                    <dd className="flex items-center gap-3">
                      <span className="min-w-0 flex-1 break-words text-small text-ink">{value}</span>
                      <Link
                        to={pathname}
                        onClick={(e) => { e.preventDefault(); goTo(owner); }}
                        className={cn(
                          "inline-flex min-h-11 min-w-11 shrink-0 items-center justify-center rounded-control text-small font-semibold text-accent hover:underline",
                          FOCUS_RING,
                        )}
                      >
                        {/* The space sits outside the hidden part: a name computed
                            from a child's text trims the child's own leading space. */}
                        Change{" "}<span className="sr-only">{term.toLowerCase()}</span>
                      </Link>
                    </dd>
                  </div>
                ))}
              </dl>
            </section>
          )}
        </div>

        {/* gap-3, as on sign in: each field already keeps a 20px error line
            under it, so gap-5 on top of that read as loose. */}
        <div key={step} className="flex flex-col gap-3 motion-safe:animate-step-fade lg:col-span-3">
          {loadFailed && step <= 1 && (
            <AuthAlert variant="error" title="Some of this form didn't load">
              IRIS couldn&apos;t load the colleges, programs and departments to choose from, or the accepted email domains.
              <div className="mt-3">
                <Button type="button" variant="outline" size="full" onClick={loadOptions}>
                  Try again
                </Button>
              </div>
            </AuthAlert>
          )}

          {step === 0 && (
            <>
              {/* A real radio group (IR-539): it announces its question, both
                  choices and which one is chosen, and the arrow keys move
                  between them. */}
              <fieldset role="radiogroup" aria-describedby={roleRefusal ? roleRefusalId : undefined}>
                <legend className="mb-1 text-sm font-medium text-ink-quiet">I am registering as</legend>
                <div className="grid grid-cols-2 gap-2">
                  {ROLES.map((value) => (
                    <label
                      key={value}
                      className={`flex min-h-11 cursor-pointer items-center gap-2.5 rounded-control border px-4 py-2.5
                        text-sm font-semibold transition-colors
                        ${role === value
                          ? SELECTED
                          : "border-field bg-surface text-ink-quiet hover:border-field"}`}
                    >
                      <input
                        type="radio"
                        name="register-role"
                        value={value}
                        checked={role === value}
                        onChange={() => switchRole(value)}
                        className="h-4 w-4 shrink-0 cursor-pointer accent-accent"
                      />
                      {value}
                    </label>
                  ))}
                </div>
                {/* The same one-line slot as the fields' (IR-1303). */}
                <div className="mt-1.5 min-h-5">
                  {roleRefusal && (
                    <p id={roleRefusalId} className="flex items-start gap-1.5 text-small text-accent">
                      <i className="fas fa-circle-exclamation mt-0.5 shrink-0" aria-hidden />
                      {roleRefusal}
                    </p>
                  )}
                </div>
              </fieldset>

              <div className="grid gap-3 sm:grid-cols-2">
                <Input id="signup-first-name" label="First name" required
                  autoComplete="given-name" {...field("first_name")} />
                <Input id="signup-last-name" label="Last name" required
                  autoComplete="family-name" {...field("last_name")} />
              </div>

              <Input id="signup-email" label="Institutional email" required type="email"
                autoComplete="email" {...field("email")} />
              {emailDomains?.length ? (
                <p className="-mt-2 text-small text-ink-quiet">
                  Accepted domains: {emailDomains.map((domain) => `@${domain}`).join(" or ")}.
                </p>
              ) : emailDomains !== null ? (
                <p className="-mt-2 text-small text-ink-quiet">Any email domain may be used.</p>
              ) : !loadFailed ? (
                <p role="status" className="-mt-2 text-small text-ink-quiet">Loading accepted email domains…</p>
              ) : null}
            </>
          )}

          {step === 1 && (
            <>
              {roleChangedTo && (
                <div role="status" className="rounded-card border border-divider bg-selected px-4 py-3 text-ink">
                  <p className="font-semibold">Your role changed to {roleChangedTo}</p>
                  <p className="mt-1 text-small">
                    Your college is kept. Choose a {roleChangedTo === "Adviser" ? "department" : "program"} instead
                    of a {roleChangedTo === "Adviser" ? "program" : "department"}.
                  </p>
                </div>
              )}

              <Select id="signup-college" label="College" required disabled={loadingRef} {...field("college_id")}>
                <option value="">{loadingRef ? "Loading…" : "Select college"}</option>
                {colleges.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </Select>

              {role === "Student" && (
                <Select id="signup-program" label="Program" required disabled={!form.college_id} {...field("course_id")}>
                  <option value="">
                    {!form.college_id ? "Select college first" : filteredCourses.length === 0 ? "No programs available" : "Select program"}
                  </option>
                  {courseGroups.map(({ deptName, courses }) => (
                    <optgroup key={deptName} label={deptName}>
                      {courses.map((c) => (
                        <option key={c.id} value={c.id}>{c.name}</option>
                      ))}
                    </optgroup>
                  ))}
                </Select>
              )}

              {role === "Adviser" && (
                <Select id="signup-department" label="Department" required disabled={!form.college_id} {...field("dept_id")}>
                  <option value="">
                    {!form.college_id ? "Select college first" : filteredDepts.length === 0 ? "No departments available" : "Select department"}
                  </option>
                  {filteredDepts.map((d) => (
                    <option key={d.id} value={d.id}>{d.name}</option>
                  ))}
                </Select>
              )}
            </>
          )}

          {step === LAST_STEP && (
            <>
              <Input
                id="signup-password"
                label="Password"
                required
                type={showPassword ? "text" : "password"}
                autoComplete="new-password"
                // No placeholder: the hint below already says it, and says it while typing.
                hint={passwordHint}
                {...field("password")}
                trailing={
                  <PasswordToggle
                    shown={showPassword}
                    onToggle={() => setShowPassword((v) => !v)}
                    what="password"
                  />
                }
              />
              <PasswordStrengthMeter password={form.password} />

              <Input
                id="signup-password2"
                label="Confirm password"
                required
                type={showPassword2 ? "text" : "password"}
                autoComplete="new-password"
                hint={password2Hint}
                {...field("password2")}
                trailing={
                  <PasswordToggle
                    shown={showPassword2}
                    onToggle={() => setShowPassword2((v) => !v)}
                    what="confirmed password"
                  />
                }
              />

              {/* The server's current notice and its two answers (ADR-054,
                  IR-790): the same notice and questions a signed-in person
                  answers. The notice opens in place, so reading it clears
                  nothing. */}
              <div className="border-t border-divider pt-5">
                <button
                  type="button"
                  id={noticeTriggerId}
                  aria-expanded={noticeOpen}
                  aria-controls={noticeId}
                  onClick={() => setNoticeOpen((v) => !v)}
                  // 44px tall, as sign-in's "Forgot password?" is (2.5.5).
                  className={`inline-flex min-h-11 items-center gap-1.5 rounded-control text-small font-semibold text-accent hover:underline ${FOCUS_RING}`}
                >
                  <i className={`fas ${noticeOpen ? "fa-chevron-up" : "fa-chevron-down"} text-label`} aria-hidden />
                  Read the data notice
                </button>
                {noticeOpen && notice && (
                  <div
                    id={noticeId}
                    role="region"
                    aria-labelledby={noticeTriggerId}
                    // It scrolls, so the keyboard must be able to reach it (axe
                    // scrollable-region-focusable).
                    tabIndex={0}
                    className="mb-4 max-h-80 overflow-y-auto rounded-control border border-divider bg-selected px-4 py-3"
                  >
                    <NoticeText notice={notice} headingLevel={3} />
                  </div>
                )}
                <NoticeAnswerFields
                  value={answers}
                  onChange={(next) => {
                    setAnswers(next);
                    setAnswerErrors((prev) => ({
                      ...(next.agree ? {} : prev.agree ? { agree: prev.agree } : {}),
                      ...(next.ai === null && prev.ai ? { ai: prev.ai } : {}),
                    }));
                  }}
                  errors={answerErrors}
                />
              </div>

              {/* Said before anything is sent, so the wait after it surprises no one (IR-533). */}
              <div>
                <p id={nextStepsId} className="text-small font-semibold text-ink-quiet">What happens next</p>
                <ol aria-labelledby={nextStepsId} className="mt-1 list-decimal space-y-0.5 pl-5 text-small text-ink-quiet">
                  <li>You verify your email with the link we send you.</li>
                  <li>An administrator reviews your request, and emails you when they decide.</li>
                </ol>
              </div>
            </>
          )}

          {/* The forward action first in the source, so a phone reads it
              first; from `sm` up Back sits on its left. `size="full"` carries
              the 44px step. */}
          <div className="mt-2 flex flex-col gap-3 sm:flex-row-reverse">
            <div className="sm:flex-1">
              {step < LAST_STEP ? (
                // Busy while the form's options and the accepted email domains
                // load: until they have, Continue has nothing to check the email
                // against and would ignore the press (IR-1417).
                <Button type="submit" variant="primary" size="full" loading={loadingRef}>
                  {step === 0 ? "Continue to affiliation" : "Continue to security"}
                </Button>
              ) : (
                <Button type="submit" variant="primary" size="full" loading={submitting}>
                  {submitting ? "Creating account…" : "Register"}
                </Button>
              )}
            </div>
            {step > 0 && (
              <div className="sm:w-28 sm:shrink-0">
                <Button type="button" variant="outline" size="full" onClick={() => goTo(step - 1)}>
                  Back
                </Button>
              </div>
            )}
          </div>
        </div>
      </form>

      <div className="mt-section-lg border-t border-divider pt-section">
        <p className="text-center text-sm text-ink-quiet">
          Already have an account?{" "}
          <Link
            to="/login"
            className={cn(
              "inline-flex min-h-11 min-w-11 items-center justify-center rounded-control font-semibold text-accent hover:underline",
              FOCUS_RING,
            )}
          >
            Sign in
          </Link>
        </p>
      </div>
    </EntryFrame>
  );
}

/**
 * The show/hide toggle in a password field's trailing slot, as on sign in
 * (IR-204). Its accessible name begins with the word it shows, so "click Show"
 * still matches for a voice user (2.5.3), and its box is 44 by 44 (2.5.5).
 */
function PasswordToggle({ shown, onToggle, what }: { shown: boolean; onToggle: () => void; what: string }) {
  return (
    <button
      type="button"
      onClick={onToggle}
      aria-label={`${shown ? "Hide" : "Show"} ${what}`}
      className="flex min-h-11 min-w-11 items-center justify-center px-1 text-sm font-semibold text-accent hover:underline"
    >
      {shown ? "Hide" : "Show"}
    </button>
  );
}
