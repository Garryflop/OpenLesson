"""Load the PA2 backlog (pa2-backlog.csv, made by docs/pa2/tools/build_tables.py) into a YouTrack project.

Only the Python standard library is used. Without --apply nothing is changed: the script shows the project, the
fields and values it found, the assignees, and the plan. Run it that way first.

    python docs/pa2/backlog/youtrack_import.py --url https://TEAM.youtrack.cloud --project OL --token perm:XXXX
    python docs/pa2/backlog/youtrack_import.py --url https://TEAM.youtrack.cloud --project OL --token perm:XXXX --apply
    ... --board "OpenLesson" adds every issue to the sprint named in the CSV column Sprint (S0 to S4) on that board

Fields set per issue: Type, Priority (Must is Critical, Should is Major, Could is Normal, Won't is Minor), State,
Assignee, Estimation (for example 10h), and a tag with the MoSCoW value (Must, Should, Could, Won't, or Course for
the course work items). The requirement IDs are in the
summary, for example "PB-02 [FR-22, NFR-8] ...". A field the project lacks is skipped with a warning.
Issues whose summary already exists are skipped, so a second run creates no duplicates. The result is written to
youtrack-mapping.csv next to the CSV.

Token: YouTrack, your avatar, Profile, Account Security, New token (scope YouTrack). Never commit or share it.
"""
import argparse
import csv
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

FIELDS = {  # CSV column -> field names in YouTrack (English or Russian interface)
    "Type": ["Type", "Тип"],
    "Priority": ["Priority", "Приоритет"],
    "State": ["State", "Состояние", "Статус"],
    "Assignee": ["Assignee", "Исполнитель", "Ответственный"],
    "Estimation": ["Estimation", "Оценка", "Оценка времени"],
}
VALUES = {  # CSV value -> value names in YouTrack
    "Critical": ["Critical", "Критичная", "Критическая"],
    "Major": ["Major", "Серьезная", "Серьёзная", "Важная", "Высокая"],
    "Normal": ["Normal", "Обычная", "Нормальная", "Средняя"],
    "Minor": ["Minor", "Незначительная", "Низкая", "Малая"],
    "Task": ["Task", "Задача"],
    "Open": ["Open", "Открыта", "Submitted", "To Do", "К выполнению"],
    "In Progress": ["In Progress", "В работе"],
    "Done": ["Done", "Fixed", "Готово", "Выполнена", "Исправлена"],
    "Won't fix": ["Won't fix", "Won't Fix", "Obsolete", "Не будет исправлена", "Не будет сделана"],
}
ISSUE_TYPE = {  # project field type -> issue field type for the REST update
    "EnumProjectCustomField": "SingleEnumIssueCustomField",
    "StateProjectCustomField": "StateIssueCustomField",
    "UserProjectCustomField": "SingleUserIssueCustomField",
    "PeriodProjectCustomField": "PeriodIssueCustomField",
}


class Api:
    def __init__(self, base: str, token: str):
        self.base, self.token = base.rstrip("/"), token

    def __call__(self, method: str, path: str, body=None):
        req = urllib.request.Request(
            self.base + path,
            data=None if body is None else json.dumps(body).encode("utf-8"),
            method=method,
            headers={"Authorization": f"Bearer {self.token}", "Accept": "application/json",
                     "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:200]}") from None


def norm(s):
    return (s or "").strip().lower().replace("ё", "е")


def load_fields(api: Api, project_id: str) -> dict:
    raw = api("GET", f"/api/admin/projects/{project_id}/customFields?fields=$type,field(name,localizedName),"
                     "bundle(values(name,localizedName))&$top=200")
    found = {}
    for f in raw:
        names = {norm(f["field"].get("name")), norm(f["field"].get("localizedName"))}
        for col, aliases in FIELDS.items():
            if col not in found and names & {norm(a) for a in aliases}:
                values = {}
                for v in (f.get("bundle") or {}).get("values") or []:
                    for k in (v.get("name"), v.get("localizedName")):
                        if k:
                            values[norm(k)] = v["name"]
                found[col] = {"name": f["field"]["name"], "type": f["$type"], "values": values}
    return found


def resolve(field: dict, value: str):
    if not field["values"]:  # user and period fields have no bundle
        return value
    for cand in VALUES.get(value, [value]):
        if norm(cand) in field["values"]:
            return field["values"][norm(cand)]
    return None


def command(api: Api, issue_id: str, query: str):
    api("POST", "/api/commands", {"query": query, "issues": [{"idReadable": issue_id}]})


def set_field(api: Api, issue_id: str, field: dict, value: str):
    """REST update first, the command language as a fallback. Returns None or an error text."""
    ftype = ISSUE_TYPE.get(field["type"])
    err = f"field type {field['type']}"
    if ftype:
        if field["type"] == "UserProjectCustomField":
            payload = {"login": value}
        elif field["type"] == "PeriodProjectCustomField":
            payload = {"presentation": value}
        else:
            payload = {"name": value}
        try:
            api("POST", f"/api/issues/{issue_id}?fields=id",
                {"customFields": [{"name": field["name"], "$type": ftype, "value": payload}]})
            return None
        except RuntimeError as e:
            err = str(e)
    try:
        command(api, issue_id, f"{field['name']} {value}")
        return None
    except RuntimeError as e:
        return f"{err}; {e}"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", required=True, help="YouTrack address, for example https://team.youtrack.cloud")
    p.add_argument("--project", required=True, help="project key, for example OL")
    p.add_argument("--token", required=True, help="permanent token perm:...")
    p.add_argument("--csv", default=str(Path(__file__).with_name("pa2-backlog.csv")))
    p.add_argument("--login", action="append", default=[], help='"Full Name=login" when a name does not match, repeatable')
    p.add_argument("--board", help="agile board name; issues are added to the sprint of the CSV column Sprint")
    p.add_argument("--apply", action="store_true", help="really create the issues (default: show the plan only)")
    a = p.parse_args()
    api = Api(a.url, a.token)

    rows = list(csv.DictReader(open(a.csv, encoding="utf-8-sig")))
    print(f"{len(rows)} backlog items in {a.csv}")

    projects = api("GET", "/api/admin/projects?fields=id,shortName,name&$top=500")
    project = next((x for x in projects if x["shortName"].lower() == a.project.lower()), None)
    if not project:
        sys.exit(f"Project {a.project} not found. Available: " + ", ".join(x["shortName"] for x in projects))
    print(f"Project: {project['name']} ({project['shortName']})")

    fields = load_fields(api, project["id"])
    for col in FIELDS:
        f = fields.get(col)
        if not f:
            print(f"  field {col}: not in the project, skipped")
            continue
        vals = sorted({r[col] for r in rows if r.get(col)}) if col in ("Type", "Priority", "State") else []
        shown = ", ".join(f"{v} -> {resolve(f, v) or 'NO VALUE'}" for v in vals)
        print(f"  field {col}: '{f['name']}'" + (f"  [{shown}]" if shown else ""))

    logins = dict(x.split("=", 1) for x in a.login)
    try:
        for u in api("GET", "/api/users?fields=login,fullName&$top=500"):
            logins.setdefault(u.get("fullName") or "", u["login"])
    except RuntimeError as e:
        print(f"User list not readable ({e}), only --login is used")
    for name in sorted({r["Assignee"] for r in rows}):
        print(f"  assignee {name}: " + (f"login {logins[name]}" if name in logins else f'NOT FOUND, add --login "{name}=login"'))

    q = urllib.parse.quote(f"project: {project['shortName']}")
    existing = {i["summary"]: i["idReadable"] for i in api("GET", f"/api/issues?query={q}&fields=idReadable,summary&$top=2000")}

    if not a.apply:
        for r in rows:
            print(f"  {'exists ' + existing[r['Summary']] if r['Summary'] in existing else 'new':12} "
                  f"{r['Priority']:8} {r['Tag']:6} {r['Estimation']:>4} {r['Sprint']}  {r['Summary']}")
        print("\nPlan only, nothing changed. Run the same command with --apply when every field and assignee is found.")
        return

    mapping, problems = [], 0
    for r in rows:
        if r["Summary"] in existing:
            mapping.append((r["Summary"].split()[0], existing[r["Summary"]], "existed"))
            continue
        issue_id = api("POST", "/api/issues?fields=idReadable",
                       {"project": {"id": project["id"]}, "summary": r["Summary"], "description": r["Description"]})["idReadable"]
        failed = []
        for col, f in fields.items():
            raw = r.get(col)
            if not raw:
                continue
            value = logins.get(raw) if col == "Assignee" else resolve(f, raw)
            if not value or set_field(api, issue_id, f, value):
                failed.append(f"{col}={raw}")
        queries = [f"tag {{{r['Tag']}}}"]
        if a.board and r.get("Sprint", "").startswith("S"):  # S0 to S4, not "none" or "stretch"
            queries.append(f"Board {{{a.board}}} {r['Sprint']}")
        for query in queries:
            try:
                command(api, issue_id, query)
            except RuntimeError:
                failed.append(query)
        problems += len(failed)
        mapping.append((r["Summary"].split()[0], issue_id, "ok" if not failed else "not set: " + ", ".join(failed)))
        print(f"  {issue_id:8} {r['Summary']}" + (f"   ! {', '.join(failed)}" if failed else ""))

    out = Path(a.csv).with_name("youtrack-mapping.csv")
    with open(out, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Backlog item", "YouTrack ID", "Result"])
        w.writerows(mapping)
    print(f"\nDone: {len(mapping)} items. Mapping: {out}." + (f" {problems} values to set by hand." if problems else ""))


if __name__ == "__main__":
    main()
