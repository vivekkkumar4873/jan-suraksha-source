"use client";

import Link from "next/link";

import { useEffect, useState } from "react";

const API = (process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000");

const links = [
  { href: "#alerts", title: "Safety Alerts", text: "See current warnings and search your district." },
  { href: "/report", title: "Report a Hazard", text: "Tell us about flooding, drains, water or fallen trees." },
  { href: "/guides", title: "Safety Guides", text: "Cold, flood, heat and lightning advice in English and Hindi." },
  { href: "/sahayak", title: "Ask Sahayak", text: "Get a quick safety tip for your question." },
];

type Alert = {
  id: string; title: string; english: string; area: string; event: string;
  sender: string; severity: string; expires: string;
};
type Data = { status: "live" | "cached"; fetched_at: string; unchecked: number; items: Alert[] };

const clean = (t: string) => t.normalize("NFC").toLowerCase();

const colors: Record<string, string> = {
  Extreme: "#D94343", Severe: "#E8710A", Moderate: "#F3A712",
};

export default function Home() {
  const [data, setData] = useState<Data | null>(null);
  const [failed, setFailed] = useState(false);
  const [word, setWord] = useState("");
  const [menu, setMenu] = useState(false);

  useEffect(() => {
    try {
      setWord(localStorage.getItem("district") ?? "");
    } catch {}
  }, []);

  function choose(value: string) {
    setWord(value);
    try {
      localStorage.setItem("district", value);
    } catch {}
  }

  useEffect(() => {
    async function load() {
      try {
        const r = await fetch(`${API}/v1/active`);
        if (!r.ok) throw new Error();
        setData(await r.json());
        setFailed(false);
      } catch {
        setData(null);
        setFailed(true);
      }
    }
    load();
    const timer = setInterval(load, 300000);
    return () => clearInterval(timer);
  }, []);

  const shown = (data?.items ?? []).filter(
    (a) =>
      new Date(a.expires).getTime() > Date.now() &&
      clean(`${a.title} ${a.english} ${a.area} ${a.event}`).includes(clean(word.trim()))
  );

  return (
    <main className="min-h-screen bg-[#F6FAFD] text-[#243447]">
      <header className="border-b border-[#E4EBF2] bg-white">
        <div className="mx-auto flex max-w-4xl flex-wrap items-center justify-between p-4">
          <span className="text-2xl font-bold text-[#1769AA]"><img src={`${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/logo.svg`} alt="" width={40} height={40} className="mr-2 inline-block" />JAN NAYVIKO</span>
          <button onClick={() => setMenu(!menu)} aria-expanded={menu}
            className="rounded-lg border border-[#E4EBF2] px-3 py-2 sm:hidden">
            Menu
          </button>
          <nav className={`${menu ? "flex" : "hidden"} w-full flex-col gap-3 pt-3 sm:flex sm:w-auto sm:flex-row sm:pt-0`}>
            {links.map((l) => (
              <Link key={l.href} href={l.href} onClick={() => setMenu(false)}>{l.title}</Link>
            ))}
          </nav>
        </div>
      </header>

      <div className="mx-auto max-w-4xl space-y-6 p-4">
        <section className="rounded-2xl bg-[#DCEEFF] p-6">
          <h1 className="text-3xl font-bold">Your Safety. Your Community. Our Shared Responsibility.</h1>
          <p className="mt-3 text-lg">Understand local safety information and help your community stay prepared.</p>
          <a href="tel:112" className="mt-4 inline-block rounded-xl bg-[#D94343] px-4 py-3 font-bold text-white">
            Emergency: call 112
          </a>
        </section>

        <section className="grid gap-4 sm:grid-cols-2">
          {links.map((l) => (
            <Link key={l.href} href={l.href}
              className="rounded-2xl border border-[#E4EBF2] bg-white p-5 shadow-sm hover:border-[#1769AA]">
              <h2 className="text-xl font-bold text-[#1769AA]">{l.title}</h2>
              <p className="mt-2 text-[#64748B]">{l.text}</p>
            </Link>
          ))}
        </section>

        <section id="alerts" className="space-y-3">
          <h2 className="text-2xl font-bold">Safety alerts</h2>
          <label className="block">
            Your district (saved on this device)
            <input value={word} onChange={(e) => choose(e.target.value)} placeholder="Patna or पटना"
              className="mt-1 w-full rounded-xl border border-[#E4EBF2] bg-white p-4 text-lg" />
          </label>
          {word && (
            <button onClick={() => choose("")} className="rounded-xl bg-[#1769AA] px-5 py-4 text-lg text-white">
              Show all India
            </button>
          )}
          {failed && (
            <p className="rounded-xl border-2 border-[#D94343] bg-white p-4">
              Live information is currently unavailable. Please consult official emergency sources.
            </p>
          )}
          {!failed && !data && <p>Loading alerts…</p>}
          {data && (
            <>
              <p className="text-[#64748B]">
                {data.status === "cached" ? "SAVED COPY" : "Live feed"} from NDMA SACHET, fetched{" "}
                {new Date(data.fetched_at).toLocaleString()}. {data.unchecked} could not be checked.
              </p>
              {shown.length === 0 && <p>No matching alerts. This does NOT mean you are safe.</p>}
              {shown.map((a) => (
                <article key={a.id} style={{ borderColor: colors[a.severity] ?? "#64748B" }}
                  className="rounded-2xl border-l-8 bg-white p-4 shadow-sm">
                  <p className="font-bold">{a.severity} warning</p>
                  <p className="text-lg">{a.title}</p>
                  <p className="mt-2 text-sm text-[#64748B]">
                    {a.sender} | valid until {new Date(a.expires).toLocaleString()}
                  </p>
                </article>
              ))}
            </>
          )}
        </section>
        <footer className="text-sm text-[#64748B]">
          JAN NAYVIKO is not a government app. Alerts come from{" "}
          <a href="https://sachet.ndma.gov.in" className="underline">NDMA SACHET</a>.
        </footer>
      </div>
    </main>
  );
}
