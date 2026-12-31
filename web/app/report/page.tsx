"use client";

import Link from "next/link";

import { FormEvent, useState } from "react";

const box = "mt-1 w-full rounded-xl border border-[#E4EBF2] bg-white p-3";

export default function ReportPage() {
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);

  async function send(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    setSending(true);
    setMessage("");
    try {
      const r = await fetch((process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000") + "/v1/reports", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(Object.fromEntries(new FormData(form))),
      });
      if (!r.ok) throw new Error();
      const d = await r.json();
      setMessage(`Report ${d.id} submitted for review. It does not guarantee immediate assistance.`);
      form.reset();
    } catch {
      setMessage("Could not send the report. Check the details and your connection.");
    }
    setSending(false);
  }

  return (
    <main className="min-h-screen bg-[#F6FAFD] p-4 text-[#243447]">
      <form onSubmit={send} className="mx-auto max-w-xl space-y-4">
        <Link href="/" className="text-[#1769AA] underline">Back to home</Link>
        <h1 className="text-3xl font-bold">Report a local hazard</h1>
        <label className="block">
          Type of hazard
          <select name="category" className={box}>
            <option value="flooding">Flooding</option>
            <option value="drainage">Blocked drain</option>
            <option value="infrastructure">Damaged public property</option>
            <option value="water">Water supply</option>
            <option value="fallen_tree">Fallen tree</option>
            <option value="other">Other</option>
          </select>
        </label>
        <label className="block">
          District
          <input name="district" required minLength={2} maxLength={60} className={box} />
        </label>
        <label className="block">
          Village or ward (no home address)
          <input name="area" required minLength={2} maxLength={80} className={box} />
        </label>
        <label className="block">
          What happened? (at least 10 characters)
          <textarea name="description" required minLength={10} maxLength={500} rows={4} className={box} />
        </label>
        <button disabled={sending} className="rounded-xl bg-[#1769AA] px-5 py-3 text-white">
          {sending ? "Sending…" : "Submit report"}
        </button>
        <p role="status">{message}</p>
      </form>
    </main>
  );
}
