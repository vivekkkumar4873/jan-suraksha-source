"use client";

import Link from "next/link";

import { FormEvent, useState } from "react";

const topics = [
  { words: ["cold", "fog", "winter", "ठंड", "शीत", "कोहरा"],
    en: "Cold: stay indoors, wear layers and keep dry. Never burn coal or wood in a closed room.",
    hi: "ठंड: घर के अंदर रहें, कई परतों में कपड़े पहनें और सूखे रहें। बंद कमरे में कोयला या लकड़ी न जलाएँ।" },
  { words: ["flood", "बाढ़"],
    en: "Flood: move to higher ground when told. Do not walk or drive through flood water.",
    hi: "बाढ़: निर्देश मिलने पर ऊँची जगह जाएँ। बाढ़ के पानी में न चलें और न गाड़ी चलाएँ।" },
  { words: ["heat", "garmi", "गर्मी", "लू"],
    en: "Heat: avoid the noon sun and drink water often. For heat stroke, cool the person and go to hospital at once.",
    hi: "गर्मी: दोपहर की धूप से बचें और बार-बार पानी पिएँ। हीट स्ट्रोक में व्यक्ति को ठंडा करें और तुरंत अस्पताल ले जाएँ।" },
  { words: ["lightning", "thunder", "storm", "बिजली", "आंधी", "तूफ़ान"],
    en: "Lightning: go indoors. Do not stand under a tree or in an open field.",
    hi: "बिजली: घर के अंदर जाएँ। पेड़ के नीचे या खुले मैदान में न रहें।" },
];

export default function SahayakPage() {
  const [question, setQuestion] = useState("");
  const [answers, setAnswers] = useState<string[]>([]);

  function ask(e: FormEvent) {
    e.preventDefault();
    const q = question.normalize("NFC").toLowerCase();
    const hindi = /[\u0900-\u097F]/.test(q);
    const found = topics
      .filter((t) => t.words.some((w) => q.includes(w.normalize("NFC"))))
      .map((t) => (hindi ? t.hi : t.en));
    setAnswers(found.length ? found : [
      "I do not have an answer for that. In an emergency call 112. / इसका उत्तर मेरे पास नहीं है। आपात स्थिति में 112 पर कॉल करें।",
    ]);
  }

  return (
    <main className="min-h-screen bg-[#F6FAFD] p-4 text-[#243447]">
      <form onSubmit={ask} className="mx-auto max-w-xl space-y-4">
        <Link href="/" className="text-[#1769AA] underline">Back to home</Link>
        <h1 className="text-3xl font-bold">Jan Suraksha Sahayak</h1>
        <p>Automatic helper with fixed safety tips. It does not check live alerts or contact emergency services.</p>
        <input value={question} onChange={(e) => setQuestion(e.target.value)} required
          aria-label="Your question" placeholder="What to do in a flood? / बाढ़ में क्या करें?"
          className="w-full rounded-xl border border-[#E4EBF2] bg-white p-3" />
        <button className="rounded-xl bg-[#1769AA] px-5 py-3 text-white">Ask / पूछें</button>
        <div role="status" className="space-y-3">
          {answers.map((a) => <p key={a} className="rounded-2xl bg-white p-4 text-lg">{a}</p>)}
        </div>
        <p>For full advice, open the <Link href="/guides" className="underline">Safety Guides</Link>.</p>
      </form>
    </main>
  );
}
