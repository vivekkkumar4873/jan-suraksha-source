"use client";

import Link from "next/link";

import { useEffect, useState } from "react";

const nidm = "https://mausam.imd.gov.in/srinagar/img/dos_donts.pdf";

const guides = [
  {
    title: "Cold wave",
    source: nidm,
    points: [
      "Stay indoors as much as possible and wear several layers.",
      "Keep dry. Change wet clothes quickly.",
      "Take warm drinks and check on children and older people.",
      "Do not drink alcohol. Do not massage frostbitten skin.",
      "Do not ignore shivering. Get warm, and get medical help if the person gets worse.",
    ],
    extra: "Never burn coal or wood for heat in a closed room. The fumes can kill.",
  },
  {
    title: "Flood",
    source: nidm,
    points: [
      "Follow official evacuation orders and move to higher ground.",
      "Do not walk, swim or drive through flood water.",
      "Stay away from power lines. Do not touch electrical items if wet.",
      "Drink boiled or chlorinated water.",
      "Do not eat food that has touched flood water.",
    ],
  },
  {
    title: "Heatwave",
    source: nidm,
    points: [
      "Avoid the sun, especially from 12 noon to 3 pm.",
      "Drink water often, even if you are not thirsty. ORS, lassi and lemon water help.",
      "Wear light, loose cotton clothes and cover your head.",
      "Never leave children or pets in a parked vehicle.",
      "Heat stroke can kill. Cool the person and take them to hospital at once.",
    ],
    extra: "Do not give a drink to anyone who is unconscious or confused.",
  },
  {
    title: "Thunderstorm and lightning",
    source: "https://mausam.imd.gov.in/Forecast/mcmarq/mcmarq_data/Thunderstorm%20&%20Lightning.pdf",
    points: [
      "If you hear thunder, you are close enough to be struck. Go indoors.",
      "Stay away from open fields, ponds, rivers and open porches.",
      "Do not shelter under a tree.",
      "Stay away from power lines and metal objects.",
      "If someone is struck, call 112. It is safe to touch them; give first aid.",
    ],
  },
];

const hindi = [
  { title: "शीत लहर",
    points: [
      "जहाँ तक हो सके घर के अंदर रहें और कई परतों में कपड़े पहनें।",
      "शरीर को सूखा रखें। गीले कपड़े तुरंत बदलें।",
      "गरम पेय लें और बच्चों व बुज़ुर्गों का ध्यान रखें।",
      "शराब न पिएँ। ठंड से सुन्न या जमी हुई त्वचा की मालिश न करें।",
      "कंपकंपी को नज़रअंदाज़ न करें। शरीर को गरम करें, हालत बिगड़े तो डॉक्टर की मदद लें।",
    ],
    extra: "बंद कमरे में गर्मी के लिए कोयला या लकड़ी कभी न जलाएँ। इसका धुआँ जानलेवा हो सकता है।" },
  { title: "बाढ़",
    points: [
      "प्रशासन के निकासी आदेश मानें और ऊँची जगह पर जाएँ।",
      "बाढ़ के पानी में न चलें, न तैरें और न गाड़ी चलाएँ।",
      "बिजली के तारों से दूर रहें। भीगे हों तो बिजली का सामान न छुएँ।",
      "उबला हुआ या क्लोरीन वाला पानी पिएँ।",
      "बाढ़ के पानी से छुआ हुआ खाना न खाएँ।",
    ] },
  { title: "लू (भीषण गर्मी)",
    points: [
      "धूप से बचें, खासकर दोपहर 12 से 3 बजे के बीच।",
      "प्यास न लगे तब भी बार-बार पानी पिएँ। ORS, लस्सी और नींबू पानी फ़ायदेमंद हैं।",
      "हल्के, ढीले सूती कपड़े पहनें और सिर ढकें।",
      "बच्चों या पालतू जानवरों को खड़ी गाड़ी में कभी न छोड़ें।",
      "हीट स्ट्रोक जानलेवा हो सकता है। व्यक्ति को ठंडा करें और तुरंत अस्पताल ले जाएँ।",
    ],
    extra: "बेहोश या भ्रमित व्यक्ति को कुछ भी पीने को न दें।" },
  { title: "आंधी-तूफ़ान और बिजली गिरना",
    points: [
      "बादल गरजने की आवाज़ सुनाई दे तो बिजली आप पर गिर सकती है। घर के अंदर जाएँ।",
      "खुले मैदान, तालाब, नदी और खुले बरामदे से दूर रहें।",
      "पेड़ के नीचे शरण न लें।",
      "बिजली की लाइनों और धातु की चीज़ों से दूर रहें।",
      "किसी पर बिजली गिरे तो 112 पर कॉल करें। उसे छूना सुरक्षित है, प्राथमिक उपचार दें।",
    ] },
];

export default function GuidesPage() {
  const [hi, setHi] = useState(false);

  useEffect(() => {
    if (!("serviceWorker" in navigator) || process.env.NODE_ENV !== "production") return;
    navigator.serviceWorker.register("/sw.js");
  }, []);
  return (
    <main className="min-h-screen bg-[#F6FAFD] p-4 text-[#243447]">
      <div className="mx-auto max-w-2xl space-y-4">
        <Link href="/" className="text-[#1769AA] underline">Back to home</Link>
        <button onClick={() => setHi(!hi)} className="block rounded-xl bg-[#1769AA] px-4 py-3 text-white">
          {hi ? "English" : "हिन्दी"}
        </button>
        <h1 className="text-3xl font-bold">{hi ? "सुरक्षा गाइड" : "Safety Guides"}</h1>
        <p>{hi ? "आपात स्थिति में 112 पर कॉल करें और स्थानीय प्रशासन के निर्देश मानें।" : "In an emergency call 112 and follow instructions from local authorities."}</p>
        {guides.map((en, i) => {
          const g = hi ? { ...hindi[i], source: en.source } : { extra: undefined, ...en };
          return (
          <details key={en.title} className="rounded-2xl bg-white p-4 shadow-sm">
            <summary className="cursor-pointer text-xl font-bold">{g.title}</summary>
            <ul className="mt-3 list-disc space-y-2 pl-5 text-lg">
              {g.points.map((p) => <li key={p}>{p}</li>)}
            </ul>
            {g.extra && <p className="mt-3 font-bold">{hi ? "जन सुरक्षा की अतिरिक्त सलाह: " : "Extra Jan Suraksha tip: "}{g.extra}</p>}
            <a href={g.source} target="_blank" rel="noreferrer"
              className="mt-3 block text-[#1769AA] underline">
              {hi ? "स्रोत पढ़ें (IMD वेबसाइट, अंग्रेज़ी)" : "Read the source (IMD website)"}
            </a>
          </details>
          );
        })}
      </div>
    </main>
  );
}
