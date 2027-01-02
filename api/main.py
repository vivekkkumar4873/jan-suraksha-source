import json
import os
import secrets
import sqlite3
import unicodedata
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Literal

import httpx
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="Jan Suraksha API")
app.add_middleware(CORSMiddleware,
                                      allow_origins=["http://localhost:3000", "https://vivekkkumar4873.github.io"],
                   allow_methods=["GET", "POST", "PATCH"],
                   allow_headers=["Content-Type", "x-admin-key"])
FEED = "https://sachet.ndma.gov.in/cap_public_website/rss/rss_india.xml"
CACHE = Path("last_alerts.json")


class AlertPage(HTMLParser):
    """Collects alerts: a title link, followed by its publication time."""

    def __init__(self):
        super().__init__()
        self.items = []
        self.field = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        link = attrs.get("href") or ""
        if tag == "a" and "FetchXMLFile" in link:
            self.items.append({"title": "", "published": None, "link": link})
            self.field = "title"
        elif tag == "span" and attrs.get("class") == "comments" and self.items:
            self.items[-1]["published"] = ""
            self.field = "published"

    def handle_endtag(self, tag):
        if tag in ("a", "span") and self.field:
            self.items[-1][self.field] = self.items[-1][self.field].strip()
            self.field = None

    def handle_data(self, data):
        if self.field:
            self.items[-1][self.field] += data


@app.get("/v1/alerts")
def alerts():
    try:
        r = httpx.get(FEED, timeout=20, follow_redirects=True,
                      headers={"User-Agent": "JanSuraksha/0.1"})
        r.raise_for_status()
        page = AlertPage()
        page.feed(r.content.decode("utf-8", errors="replace"))
        if not page.items:
            print(r.text[:300])
            raise ValueError("No alerts found in the page")
    except (httpx.HTTPError, ValueError) as error:
        print("Feed problem:", repr(error))
        data = load_json(CACHE)
        if data:
            data["status"] = "cached"
            return data
        raise HTTPException(503, "Live information is unavailable. "
                                 "Please check official emergency sources.")

    data = {
        "status": "live",
        "source": "NDMA SACHET",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "items": page.items,
    }
    CACHE.write_text(json.dumps(data), encoding="utf-8")
    return data


NS = {"c": "urn:oasis:names:tc:emergency:cap:1.2"}
SAVED = Path("saved_records.json")


def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


DETAILS = load_json(SAVED) or {}  # full records already downloaded


def read_record(xml):
    root = ET.fromstring(xml)

    def get(node, name):
        return (node.findtext("c:" + name, "", NS) or "").strip()

    infos = root.findall("c:info", NS)
    by_language = {get(i, "language")[:2].lower(): i for i in infos}
    info = by_language.get("en", infos[0])
    hindi = by_language.get("hi", info)
    return {
        "id": get(root, "identifier"),
        "sender": get(root, "sender"),
        "status": get(root, "status"),
        "type": get(root, "msgType"),
        "replaces": [part.split(",")[1]
                     for part in get(root, "references").split()
                     if part.count(",") >= 2],
        "event": get(info, "event"),
        "severity": get(info, "severity"),
        "expires": get(info, "expires"),
        "title": get(hindi, "headline"),
        "english": get(info, "headline"),
        "area": " ".join(a.text or "" for a in
                         info.findall("c:area/c:areaDesc", NS)),
    }


def detail(item):
    link = item["link"]
    if link not in DETAILS:
        try:
            r = httpx.get(link, timeout=20,
                          headers={"User-Agent": "JanSuraksha/0.1"})
            r.raise_for_status()
            DETAILS[link] = read_record(r.content)
        except Exception as error:
            print("Record problem:", link, repr(error))
            return None
    return {**DETAILS[link], "link": link, "published": item["published"]}


@app.get("/v1/active")
def active():
    data = alerts()
    with ThreadPoolExecutor(5) as pool:
        records = list(pool.map(detail, data["items"]))
    SAVED.write_text(json.dumps(dict(DETAILS)), encoding="utf-8")
    good = [r for r in records if r]
    # Also use saved records, so an old warning stays replaced even after
    # its update or cancellation leaves the feed.
    replaced = {i for r in list(DETAILS.values()) if r["status"] == "Actual"
                and r["type"] in ("Update", "Cancel") for i in r["replaces"]}
    now = datetime.now(timezone.utc)
    items = []
    unchecked = len(records) - len(good)
    for r in good:
        try:
            expired = datetime.fromisoformat(r["expires"]) <= now
        except (ValueError, TypeError):
            unchecked += 1
            continue
        if (not expired and r["status"] == "Actual"
                and r["type"] in ("Alert", "Update") and r["id"] not in replaced):
            items.append(r)
    return {"status": data["status"], "fetched_at": data["fetched_at"],
            "unchecked": unchecked, "items": items}


def clean(text):
    return unicodedata.normalize("NFC", text).casefold()


@app.get("/v1/search")
def search(q: str = Query(min_length=2)):
    data = active()
    words = clean(q).split()
    found = []
    for a in data["items"]:
        text = clean(" ".join([a["title"], a["english"],
                               a["area"], a["event"]]))
        if all(w in text for w in words):
            found.append(a)
    return {**data, "items": found, "matches": len(found),
            "warning": "No match does NOT mean you are safe. "
                       "Check official sources."}


# ---------- Community hazard reports ----------
DB = "reports.db"
Status = Literal["Submitted", "Under Review", "Verified",
                 "Forwarded", "Resolved"]


class Report(BaseModel):
    category: Literal["flooding", "drainage", "infrastructure",
                      "water", "fallen_tree", "other"]
    district: str = Field(min_length=2, max_length=60)
    area: str = Field(min_length=2, max_length=80,
                      description="Village or ward only, no home address")
    description: str = Field(min_length=10, max_length=500)


def query(sql, params=()):
    with closing(sqlite3.connect(DB)) as con, con:
        con.row_factory = sqlite3.Row
        cur = con.execute(sql, params)
        return [dict(r) for r in cur.fetchall()], cur.lastrowid


query("""CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY, category TEXT, district TEXT, area TEXT,
    description TEXT, status TEXT DEFAULT 'Submitted', created_at TEXT)""")
query("""CREATE TABLE IF NOT EXISTS history (
    report_id INTEGER, status TEXT, changed_by TEXT, changed_at TEXT)""")


@app.post("/v1/reports", status_code=201)
def create_report(r: Report):
    _, new_id = query(
        "INSERT INTO reports (category, district, area, description, "
        "created_at) VALUES (?,?,?,?,?)",
        (r.category, r.district, r.area, r.description,
         datetime.now(timezone.utc).isoformat()))
    return {"id": new_id, "status": "Submitted",
            "note": "A report does not guarantee immediate assistance."}


@app.get("/v1/reports")
def public_reports(district: str = ""):
    rows = query("SELECT * FROM reports WHERE status IN "
                 "('Verified','Forwarded','Resolved') ORDER BY id DESC")[0]
    return [r for r in rows
            if not district or clean(r["district"]) == clean(district)]


@app.patch("/v1/reports/{report_id}")
def update_status(report_id: int, status: Status,
                  changed_by: str = Query(min_length=2, max_length=40),
                  x_admin_key: str = Header()):
    key = os.getenv("ADMIN_KEY", "")
    if not key or not secrets.compare_digest(x_admin_key.encode(),
                                             key.encode()):
        raise HTTPException(401, "Invalid admin key")
    if not query("SELECT id FROM reports WHERE id=?", (report_id,))[0]:
        raise HTTPException(404, "Report not found")
    query("UPDATE reports SET status=? WHERE id=?", (status, report_id))
    query("INSERT INTO history VALUES (?,?,?,?)",
          (report_id, status, changed_by,
           datetime.now(timezone.utc).isoformat()))
    return {"id": report_id, "status": status}


@app.get("/app", response_class=HTMLResponse)
def screen():
    return PAGE


PAGE = """
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<body style="font-family:sans-serif; background:#F6FAFD; padding:16px">
<h1 style="color:#1769AA">Jan Suraksha</h1>
<input id="word" placeholder="Fog, Dehradun, कोहरा">
<button onclick="load()">Search</button>
<button onclick="notifyOn()">Turn on alerts for this word</button>
<p id="info"></p>
<div id="list"></div>
<script>
const seen = new Set();
let watch = "", timer;
async function get(q) {
  const url = q.length > 1 ? "/v1/search?q=" + encodeURIComponent(q)
                           : "/v1/active";
  const r = await fetch(url);
  if (!r.ok) throw 0;
  return r.json();
}
async function load() {
  info.textContent = "Loading...";
  list.textContent = "";
  try {
    const d = await get(word.value.trim());
    info.textContent = (d.status == "cached" ? "SAVED COPY" : "Live feed")
      + ", fetched " + new Date(d.fetched_at).toLocaleString()
      + ". " + d.items.length + " alerts shown, " + d.unchecked
      + " could not be checked.";
    if (!d.items.length)
      info.textContent += " No alerts shown does NOT mean you are safe.";
    for (const a of d.items) {
      const card = document.createElement("p");
      card.style = "background:white; padding:12px; border-radius:8px; white-space:pre-line";
      card.textContent = a.title + "\\n" + a.sender + " | " + a.severity
        + " | valid until " + new Date(a.expires).toLocaleString();
      list.append(card);
    }
  } catch (e) {
    info.textContent = "Alerts unavailable. Check official sources.";
  }
}
async function check() {
  try {
    const d = await get(watch);
    const fresh = d.items.filter(a => !seen.has(a.id));
    fresh.forEach(a => seen.add(a.id));
    if (fresh.length) {
      try {
        new Notification("Jan Suraksha: " + fresh.length + " alert(s)",
                         { body: fresh[0].title });
      } catch (e) {
        info.textContent = "This browser cannot show notifications.";
      }
    }
  } catch (e) {
    info.textContent = "Could not check for new alerts.";
  }
}
async function notifyOn() {
  watch = word.value.trim();
  if (watch.length < 2) { info.textContent = "Type your district first."; return; }
  if (!("Notification" in window)) {
    info.textContent = "Notifications do not work here. Search still works.";
    return;
  }
  if (await Notification.requestPermission() != "granted") {
    info.textContent = "Please allow notifications.";
    return;
  }
  clearInterval(timer);
  seen.clear();
  check();
  timer = setInterval(check, 300000);
  info.textContent = "Watching for: " + watch + ". Keep this page open.";
}
load();
setInterval(load, 300000);
</script>
"""


@app.get("/v1/admin/reports")
def admin_reports(x_admin_key: str = Header()):
    key = os.getenv("ADMIN_KEY", "")
    if not key or not secrets.compare_digest(x_admin_key.encode(), key.encode()):
        raise HTTPException(401, "Invalid admin key")
    return query("SELECT * FROM reports ORDER BY id DESC")[0]


# ---------- Basic protection ----------
import time

from fastapi.responses import JSONResponse

HITS = {}


def recent(name, seconds):
    now = time.monotonic()
    HITS[name] = [t for t in HITS.get(name, []) if now - t < seconds]
    return HITS[name]


@app.middleware("http")
async def protect(request, call_next):
    path, method = request.url.path, request.method
    ip = request.client.host if request.client else "unknown"
    new_report = method == "POST" and path == "/v1/reports"
    admin = (method == "PATCH" and path.startswith("/v1/reports/")) or (
        method == "GET" and path == "/v1/admin/reports")

    if new_report:
        hits = recent("report:" + ip, 600)
        if len(hits) >= 5:
            return JSONResponse({"detail": "Too many reports. Try later."}, 429)
        hits.append(time.monotonic())
    if admin:
        if len(os.getenv("ADMIN_KEY", "")) < 12:
            return JSONResponse({"detail": "Set an ADMIN_KEY of 12+ characters."}, 503)
        if len(recent("admin:" + ip, 900)) >= 5:
            return JSONResponse({"detail": "Too many wrong keys. Wait 15 minutes."}, 429)

    response = await call_next(request)
    if admin and response.status_code == 401:
        HITS["admin:" + ip].append(time.monotonic())
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response

from push import setup
setup(app, active, clean)

from ask import setup as setup_ask
setup_ask(app)

from speak import setup as setup_speak
setup_speak(app)

from listen import setup as setup_listen
setup_listen(app)
