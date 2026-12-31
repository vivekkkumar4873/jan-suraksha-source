"use client";

import { useState } from "react";

const API = (process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000");
const box = "rounded-xl border border-[#E4EBF2] bg-white p-3";
const button = "rounded-xl bg-[#1769AA] px-4 py-3 text-white";
const statuses = ["Submitted", "Under Review", "Verified", "Forwarded", "Resolved"];

type Report = {
  id: number; category: string; district: string; area: string;
  description: string; status: string;
};

export default function AdminPage() {
  const [key, setKey] = useState("");
  const [name, setName] = useState("");
  const [reports, setReports] = useState<Report[]>([]);
  const [message, setMessage] = useState("");

  async function load() {
    try {
      const r = await fetch(`${API}/v1/admin/reports`, { headers: { "x-admin-key": key } });
      if (r.status === 401) { setReports([]); setMessage("Wrong admin key."); return; }
      if (!r.ok) throw new Error();
      const list = await r.json();
      setReports(list);
      setMessage(`${list.length} report(s).`);
    } catch {
      setMessage("Cannot reach the API. Is it running?");
    }
  }

  async function change(id: number, status: string) {
    if (name.trim().length < 2) { setMessage("Type your name first."); return; }
    try {
      const q = new URLSearchParams({ status, changed_by: name.trim() });
      const r = await fetch(`${API}/v1/reports/${id}?${q}`, {
        method: "PATCH", headers: { "x-admin-key": key },
      });
      if (!r.ok) throw new Error();
      await load();
    } catch {
      setMessage("Could not change the status.");
    }
  }

  return (
    <main className="min-h-screen bg-[#F6FAFD] p-4 text-[#243447]">
      <div className="mx-auto max-w-2xl space-y-3">
        <h1 className="text-3xl font-bold">Review reports</h1>
        <input type="password" placeholder="Admin key" value={key}
          onChange={(e) => setKey(e.target.value)} className={`${box} w-full`} />
        <input placeholder="Your name" value={name} maxLength={40}
          onChange={(e) => setName(e.target.value)} className={`${box} w-full`} />
        <button onClick={load} className={button}>Show reports</button>
        <p role="status">{message}</p>
        {reports.map((r) => (
          <article key={r.id} className="rounded-2xl bg-white p-4 shadow-sm">
            <p className="font-bold">#{r.id} {r.category}: {r.area}, {r.district}</p>
            <p>{r.description}</p>
            <label className="mt-2 block">
              Status{" "}
              <select value={r.status} onChange={(e) => change(r.id, e.target.value)} className={box}>
                {statuses.map((s) => <option key={s}>{s}</option>)}
              </select>
            </label>
          </article>
        ))}
      </div>
    </main>
  );
}
