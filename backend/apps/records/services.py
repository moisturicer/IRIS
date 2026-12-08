import re
from datetime import date

import pyexcel
from django.contrib.postgres.search import SearchVector
from core.enums import RecordTypeName
from core.text_limits import too_long, too_long_message
from .models import Record, RecordOwner, RecordView


def update_search_vector(record: Record):
    """
    Rebuild the PostgreSQL full-text search vector for one record.
    Called from a post_save signal after title/abstract changes.
    """
    Record.objects.filter(pk=record.pk).update(
        search_vector=(
            SearchVector("title", weight="A") +
            SearchVector("abstract", weight="B")
        )
    )


class NotAnOwner(ValueError):
    """`set_primary_owner` was asked to make someone who doesn't own the paper its Contact person."""


def set_primary_owner(record: Record, user) -> RecordOwner:
    """
    Make `user`, already an owner of `record`, its Contact person (ADR-051 decision 27).

    Never adds an owner: a `user` with no ownership row raises `NotAnOwner`
    before anything is written. The old Contact person is cleared and the new
    one set in one transaction, with the paper's ownership rows locked, so the
    paper never has zero or two. Returns the new Contact person's row.
    """
    from django.db import transaction

    with transaction.atomic():
        rows = list(RecordOwner.objects.select_for_update().filter(record=record).order_by("pk"))
        target = next((row for row in rows if row.user_id == user.pk), None)
        if target is None:
            raise NotAnOwner(f"user {user.pk} does not own record {record.pk}")
        RecordOwner.objects.filter(record=record, is_primary=True).exclude(pk=target.pk) \
            .update(is_primary=False)
        if not target.is_primary:
            target.is_primary = True
            target.save(update_fields=["is_primary"])
    return target


def soft_delete_record(record: Record, deleted_by, *, reason=None):
    """
    Mark a record as deleted without removing it from the DB.

    The status move is the table's (IR-136 stage 2); the deletion bookkeeping --
    the flag, who did it and when -- is not workflow data and stays here. Two
    writes rather than one, both inside `apply()`'s transaction.
    """
    from django.utils import timezone
    from . import lifecycle

    lifecycle.apply(record, lifecycle.WorkflowEvent.SOFT_DELETE, deleted_by, reason=reason)
    record.is_deleted = True
    record.deleted_at = timezone.now()
    record.deleted_by = deleted_by
    record.save(update_fields=["is_deleted", "deleted_at", "deleted_by", "updated_at"])
    # Who viewed the paper goes with it (IR-369). This is the final deletion:
    # only a paper still awaiting its delete review can be restored.
    RecordView.objects.filter(record=record).delete()


def parse_excel_import(file) -> tuple[list[dict], list[str]]:
    """
    Parse a .xls or .xlsx spreadsheet and return (rows, errors).
    Uses pyexcel with its pyexcel-xls / pyexcel-xlsx plugins (see
    requirements/base.txt). pyexcel is imported at module level, not caught
    here: a missing dependency is a broken deployment, and reporting it as a
    skipped row is what hid it until IR-315.

    Expected columns (header row 1 — case-insensitive):
      Title, Abstract, Year Accomplished, Year Completed,
      Record Type, Classification, PSCED Classification,
      Is IP, For Commercialization, Community Extension, Authors

    Rules:
    - Only the first sheet is read. The template's second sheet, "How to fill
      this in", holds an example row that must never import (IR-639).
    - Processing stops when the first cell of a row equals "END OF RECORDS".
      The template no longer ships one; staff may add it.
    - Completely blank rows are silently skipped.
    - Authors are separated by commas or semicolons (e.g. "Juan Dela Cruz; Maria Santos").
    - Boolean columns accept: TRUE / FALSE / YES / NO / 1 / 0 (case-insensitive).

    This only reads the sheet. Whether a row's values can be accepted --
    Title present, years, names -- is `check_import_row`'s (IR-638), which
    reports every problem in a row rather than the first.
    - Optional Origin declares provenance; omitted or blank means unknown.

    Returns
    -------
    rows   : one dict per data row, cells as text, with its sheet ``row_num``
    errors : human-readable strings for a file that could not be read
    """
    import os

    file_name = getattr(file, "name", "upload.xlsx")
    ext = os.path.splitext(file_name)[1].lower()
    file_type = "xls" if ext == ".xls" else "xlsx"

    try:
        if ext == ".csv":
            # A CSV is read here, not by pyexcel: it must be UTF-8 (a BOM from
            # Excel is fine), and the cells are text like a sheet's (IR-1138).
            import csv
            import io

            text = file.read()
            text = text.decode("utf-8-sig") if isinstance(text, bytes) else text
            all_rows = [tuple(r) for r in csv.reader(io.StringIO(text))]
        else:
            book = pyexcel.get_book(file_stream=file, file_type=file_type)
            all_rows = book.sheet_by_index(0).to_array()
    except Exception as exc:
        return [], [f"Could not open file: {exc}. Make sure it is a valid .xls, .xlsx or UTF-8 .csv file."]

    rows_iter = iter(all_rows)

    # --- Read and index the header row --------------------------------------
    try:
        raw_headers = next(rows_iter)
    except StopIteration:
        return [], ["The file appears to be empty."]

    header_map: dict[str, int] = {
        str(h).strip().lower(): idx
        for idx, h in enumerate(raw_headers)
        if h is not None
    }

    # --- Helper closures ----------------------------------------------------
    def get_col(row: tuple, name: str) -> str | None:
        idx = header_map.get(name.lower())
        if idx is None or idx >= len(row):
            return None
        val = row[idx]
        return str(val).strip() if val is not None and str(val).strip() != "" else None

    def parse_bool(val: str | None) -> bool:
        return str(val).strip().upper() in ("TRUE", "YES", "1", "Y") if val else False

    # --- Parse data rows ----------------------------------------------------
    records: list[dict] = []
    errors:  list[str]  = []

    for row_num, row in enumerate(rows_iter, start=2):
        # Stop on END OF RECORDS sentinel
        first_cell = row[0] if row else None
        if first_cell and str(first_cell).strip().upper() == "END OF RECORDS":
            break

        # Skip blank rows
        if all(cell is None or str(cell).strip() == "" for cell in row):
            continue

        authors_raw = get_col(row, "authors") or ""
        # Commas as before, or semicolons, which a CSV can hold unquoted (IR-1138).
        authors = [a.strip() for a in re.split(r"[;,]", authors_raw) if a.strip()]

        records.append({
            "row_num":               row_num,
            "title":                 get_col(row, "title"),
            "origin":                get_col(row, "origin"),
            "publication_year":      get_col(row, "publication year"),
            "abstract":              get_col(row, "abstract") or "",
            "year_accomplished":     get_col(row, "year accomplished"),
            "year_completed":        get_col(row, "year completed"),
            "record_type_name":      get_col(row, "record type"),
            "classification_name":   get_col(row, "classification"),
            "psced_name":            get_col(row, "psced classification"),
            "is_ip":                 parse_bool(get_col(row, "is ip")),
            "for_commercialization": parse_bool(get_col(row, "for commercialization")),
            "community_extension":   parse_bool(get_col(row, "community extension")),
            "authors":               authors,
            "file_name":             get_col(row, "file name"),
        })

    return records, errors


#: The earliest year an imported record may carry (IR-638); the latest is next year.
EARLIEST_IMPORT_YEAR = 1900


class ImportChoices:
    """
    The names an import row may use, each looked up once per file, ignoring
    case (IR-638). Loaded at the start of an import, not per row.
    """

    def __init__(self):
        from .models import Classification, PSCEDClassification, RecordType

        # A retired type takes no new paper, imported ones included (IR-1380).
        self.record_types = {t.name.lower(): t for t in RecordType.objects.filter(retired_at__isnull=True)}
        # A retired Area takes no new paper either (IR-1397).
        self.classifications = {
            c.name.lower(): c for c in Classification.objects.filter(retired_at__isnull=True)
        }
        self.psced = {p.name.lower(): p for p in PSCEDClassification.objects.all()}


#: A year cell as a spreadsheet gives it: a whole number, or one written as a
#: float (``2021.0``). Not ``float()``, which would also read "2_024" or "2.024e3".
_YEAR_CELL = re.compile(r"(\d{1,9})(?:\.0+)?")


def _accepted_names(names: dict) -> str:
    """The names a column accepts, for an error message."""
    return ", ".join(sorted((choice.name for choice in names.values()), key=str.lower)) or "(none)"


def check_import_row(row: dict, choices: ImportChoices) -> tuple[dict, list[str]]:
    """
    A parsed row's values as the Record will hold them, and every reason the
    row cannot be imported (IR-638).

    The import publishes with no review, so a value the system cannot accept
    skips the row and says why, under the same rule as a missing Title:
    - Title is required.
    - A year is blank, or a whole number from 1900 to next year, and Year
      Completed is not earlier than Year Accomplished.
    - Record Type, Classification and PSCED Classification must match an
      existing name, ignoring case. A blank Classification or PSCED stays
      blank; a blank Record Type is Project.
    - Origin is blank (unknown) or one of `Record.Origin`, exactly, and is
      never reclassified. Publication Year is blank or a whole year from 1 to
      9999 (IR-563), a wider range because a reference can be old.

    Each problem names its column and the value given, and a name lists the
    accepted ones. The row is imported only when the list is empty.
    """
    problems: list[str] = []
    latest = date.today().year + 1

    if not row["title"]:
        problems.append("Title is required")
    if too_long(row.get("abstract")):
        problems.append(too_long_message("Abstract").removesuffix("."))

    def year(column: str, raw: str | None, earliest: int, last: int) -> int | None:
        if raw is None:
            return None
        cell = _YEAR_CELL.fullmatch(raw)
        value = int(cell.group(1)) if cell else None
        if value is None or not earliest <= value <= last:
            problems.append(f'{column} "{raw}" is not a year from {earliest} to {last}')
            return None
        return value

    accomplished = year("Year Accomplished", row["year_accomplished"], EARLIEST_IMPORT_YEAR, latest)
    completed = year("Year Completed", row["year_completed"], EARLIEST_IMPORT_YEAR, latest)
    publication = year("Publication Year", row["publication_year"], 1, 9999)
    if accomplished is not None and completed is not None and completed < accomplished:
        problems.append(f'Year Completed "{completed}" is earlier than Year Accomplished "{accomplished}"')

    def look_up(column: str, raw: str | None, names: dict):
        if raw is None:
            return None
        found = names.get(raw.lower())
        if found is None:
            problems.append(f'{column} "{raw}" is not one of: {_accepted_names(names)}')
        return found

    if row["record_type_name"] is None:
        # Blank keeps the documented default, which a database may lack.
        record_type = choices.record_types.get(RecordTypeName.PROJECT.lower())
        if record_type is None:
            problems.append(f'Record Type is blank and its default "{RecordTypeName.PROJECT}" does not exist')
    else:
        record_type = look_up("Record Type", row["record_type_name"], choices.record_types)
    classification = look_up("Classification", row["classification_name"], choices.classifications)
    psced = look_up("PSCED Classification", row["psced_name"], choices.psced)

    origin = row["origin"] or Record.Origin.UNKNOWN
    if origin not in Record.Origin.values:
        problems.append(f'Origin "{origin}" is not one of: {", ".join(Record.Origin.values)}')

    return {
        "title":                 row["title"],
        "origin":                origin,
        "publication_year":      publication,
        "abstract":              row["abstract"],
        "year_accomplished":     accomplished,
        "year_completed":        completed,
        "record_type":           record_type,
        "classification":        classification,
        "psced":                 psced,
        "is_ip":                 row["is_ip"],
        "for_commercialization": row["for_commercialization"],
        "community_extension":   row["community_extension"],
    }, problems


def check_import_pdf(row: dict, pdfs: dict, taken: dict, *, user) -> tuple[object | None, list[str]]:
    """
    The PDF a row names in its File Name column, and every reason it cannot be
    attached (IR-1138). `pdfs` maps a lower-cased file name to the uploaded
    file; `taken` maps a file name to the row that already uses it, so one PDF
    is never attached to two records. A blank File Name is fine: the row is
    imported with no manuscript, as before. `user` is who imports, for the
    audit of a PDF the malware scan refuses (ADR-074).
    """
    from apps.documents.scanning import upload_problem
    from apps.documents.validators import pdf_upload_problem

    name = row.get("file_name")
    if not name:
        return None, []
    key = name.lower()
    pdf = pdfs.get(key)
    if pdf is None:
        return None, [f'File Name "{name}" was not uploaded with the sheet']
    if key in taken:
        return None, [f'File Name "{name}" is already used by row {taken[key]}']
    problem = pdf_upload_problem(pdf) or upload_problem(pdf, user=user, where="record_import")
    if problem:
        return None, [f'File Name "{name}": {problem}']
    taken[key] = row["row_num"]
    return pdf, []


def queue_manuscript_extraction(record: Record) -> None:
    """
    Send `record`'s manuscript to extraction, after commit, so the chunker
    reads the file the record now names (IR-195 / ADR-013's 2026-09-08
    amendment). Called by every write that changes `abstract_file` through the
    API, except an owner's revised manuscript, which is sent when its new
    version is submitted (IR-273).
    """
    from django.db import transaction

    from apps.documents.sources import reset_manuscript

    with transaction.atomic():
        record = Record.objects.select_for_update().get(pk=record.pk)
        reset_manuscript(record)
