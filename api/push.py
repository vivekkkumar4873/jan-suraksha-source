"""Push notifications for JAN NAYVIKO. Needs DATABASE_URL."""
import base64
import json
import os
import time
from urllib.parse import urlparse

import psycopg
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import BackgroundTasks, HTTPException
from pydantic import BaseModel, Field
from pywebpush import WebPushException, webpush

SITE = "https://vivekkkumar4873.github.io/jan-suraksha/"
HOSTS = ("fcm.googleapis.com", "push.services.mozilla.com",
         "push.apple.com", "notify.windows.com")
LAST = {"check": 0.0}


class Sub(BaseModel):
    endpoint: str = Field(max_length=1000)
    keys: dict[str, str]


class Subscribe(BaseModel):
    subscription: Sub
    district: str = Field(min_length=2, max_length=60)


class Unsubscribe(BaseModel):
    endpoint: str = Field(max_length=1000)


def db(sql, params=()):
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        raise HTTPException(503, "DATABASE_URL is not set.")
    with psycopg.connect(url, prepare_threshold=None, connect_timeout=20) as con:
        cur = con.execute(sql, params)
        return cur.fetchall() if cur.description else []


def b64(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def keys():
    """Creates the notification keys once and keeps them in the database."""
    db("CREATE TABLE IF NOT EXISTS config (name TEXT PRIMARY KEY, value TEXT)")
    db("CREATE TABLE IF NOT EXISTS subs (endpoint TEXT PRIMARY KEY, data TEXT, district TEXT)")
    db("CREATE TABLE IF NOT EXISTS sent (endpoint TEXT, alert_id TEXT, PRIMARY KEY (endpoint, alert_id))")
    rows = db("SELECT value FROM config WHERE name='vapid'")
    if not rows:
        key = ec.generate_private_key(ec.SECP256R1())
        pair = {
            "private": b64(key.private_numbers().private_value.to_bytes(32, "big")),
            "public": b64(key.public_key().public_bytes(
                serialization.Encoding.X962,
                serialization.PublicFormat.UncompressedPoint)),
        }
        db("INSERT INTO config VALUES ('vapid', %s) ON CONFLICT DO NOTHING", (json.dumps(pair),))
        rows = db("SELECT value FROM config WHERE name='vapid'")
    return json.loads(rows[0][0])


def send(endpoint, data, title, body):
    try:
        webpush(json.loads(data), json.dumps({"title": title, "body": body}),
                vapid_private_key=keys()["private"],
                vapid_claims={"sub": SITE}, ttl=3600, timeout=15)
        return True
    except WebPushException as error:
        if error.response is not None and error.response.status_code in (404, 410):
            db("DELETE FROM subs WHERE endpoint=%s", (endpoint,))
        print("Push problem:", type(error).__name__)
    except Exception as error:
        print("Push problem:", type(error).__name__)
    return False


def setup(app, active, clean):
    def check():
        alerts = active()["items"]
        for endpoint, data, district in db("SELECT endpoint, data, district FROM subs"):
            done = {r[0] for r in db("SELECT alert_id FROM sent WHERE endpoint=%s", (endpoint,))}
            new = [a for a in alerts if a["id"] not in done and clean(district) in
                   clean(f"{a['title']} {a['english']} {a['area']} {a['event']}")]
            if new and send(endpoint, data, f"Alert for {district} ({len(new)})",
                            new[0]["title"][:180] + " | Source: NDMA SACHET"):
                for a in new:
                    db("INSERT INTO sent VALUES (%s,%s) ON CONFLICT DO NOTHING", (endpoint, a["id"]))

    @app.get("/v1/push/key")
    def public_key():
        return {"key": keys()["public"]}

    @app.post("/v1/push/subscribe")
    def subscribe(s: Subscribe):
        url = urlparse(s.subscription.endpoint)
        host = url.hostname or ""
        if url.scheme != "https" or not any(host == h or host.endswith("." + h) for h in HOSTS):
            raise HTTPException(400, "Unknown notification service.")
        keys()
        if db("SELECT count(*) FROM subs")[0][0] >= 500:
            raise HTTPException(503, "Subscriber limit reached.")
        data = s.subscription.model_dump_json()
        db("INSERT INTO subs VALUES (%s,%s,%s) ON CONFLICT (endpoint) "
           "DO UPDATE SET data=EXCLUDED.data, district=EXCLUDED.district",
           (s.subscription.endpoint, data, s.district.strip()))
        ok = send(s.subscription.endpoint, data, "JAN NAYVIKO",
                  f"Notifications are on for {s.district.strip()}.")
        return {"subscribed": True, "test_sent": ok}

    @app.post("/v1/push/unsubscribe")
    def unsubscribe(u: Unsubscribe):
        db("DELETE FROM subs WHERE endpoint=%s", (u.endpoint,))
        db("DELETE FROM sent WHERE endpoint=%s", (u.endpoint,))
        return {"subscribed": False}

    @app.post("/v1/push/check", status_code=202)
    def run_check(tasks: BackgroundTasks):
        if time.monotonic() - LAST["check"] > 300:
            LAST["check"] = time.monotonic()
            tasks.add_task(check)
        return {"accepted": True}
