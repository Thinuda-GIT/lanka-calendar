// Renders the holiday table from data.json. No tracking, no third-party scripts.
const TEXT = {
  en: {
    title: "Sri Lanka holidays",
    tagline: "Public, bank, mercantile and Poya holidays from official sources.",
    year: "Year",
    subscribe: "Add to your calendar",
    subscribeHelp: "Subscribe once and new years appear automatically.",
    date: "Date",
    holiday: "Holiday",
    public: "Public",
    bank: "Bank",
    mercantile: "Mercantile",
    sources: "Sources",
    developers: "For developers",
    disclaimer:
      "Always check the official gazette for legal purposes. Found a mistake? Please open an issue.",
    next: (name, days) =>
      days === 0 ? `Today is ${name}.` : `Next holiday: ${name}, in ${days} day${days === 1 ? "" : "s"}.`,
    provisional: "This year is provisional: it has not been confirmed by an official source yet.",
    checked: "Checked on",
  },
  si: {
    title: "ශ්‍රී ලංකා නිවාඩු දින",
    tagline: "නිල මූලාශ්‍රවලින් ලබාගත් රජයේ, බැංකු, වෙළඳ සහ පොහොය නිවාඩු දින.",
    year: "වර්ෂය",
    subscribe: "ඔබගේ දින දර්ශනයට එක් කරන්න",
    subscribeHelp: "එක් වරක් දායක වූ විට නව වර්ෂ ස්වයංක්‍රීයව එකතු වේ.",
    date: "දිනය",
    holiday: "නිවාඩුව",
    public: "රජයේ",
    bank: "බැංකු",
    mercantile: "වෙළඳ",
    sources: "මූලාශ්‍ර",
    developers: "සංවර්ධකයින් සඳහා",
    disclaimer: "නීතිමය කටයුතු සඳහා සෑම විටම නිල ගැසට් පත්‍රය පරීක්ෂා කරන්න. වැරැද්දක් දුටුවොත් issue එකක් විවෘත කරන්න.",
    next: (name, days) => (days === 0 ? `අද ${name}.` : `ඊළඟ නිවාඩුව: ${name}, දින ${days}කින්.`),
    provisional: "මෙම වර්ෂයේ දත්ත තවමත් නිල මූලාශ්‍රයකින් තහවුරු කර නැත.",
    checked: "පරීක්ෂා කළ දිනය",
  },
  ta: {
    title: "இலங்கை விடுமுறை நாட்கள்",
    tagline: "அதிகாரப்பூர்வ மூலங்களிலிருந்து பொது, வங்கி, வர்த்தக மற்றும் போயா விடுமுறைகள்.",
    year: "ஆண்டு",
    subscribe: "உங்கள் நாட்காட்டியில் சேர்க்கவும்",
    subscribeHelp: "ஒருமுறை குழுசேர்ந்தால் புதிய ஆண்டுகள் தானாக வரும்.",
    date: "திகதி",
    holiday: "விடுமுறை",
    public: "பொது",
    bank: "வங்கி",
    mercantile: "வர்த்தக",
    sources: "மூலங்கள்",
    developers: "உருவாக்குநர்களுக்கு",
    disclaimer: "சட்ட நோக்கங்களுக்கு எப்போதும் அதிகாரப்பூர்வ வர்த்தமானியைச் சரிபார்க்கவும். தவறு கண்டால் issue ஒன்றைத் திறக்கவும்.",
    next: (name, days) => (days === 0 ? `இன்று ${name}.` : `அடுத்த விடுமுறை: ${name}, ${days} நாட்களில்.`),
    provisional: "இந்த ஆண்டின் தரவு இன்னும் அதிகாரப்பூர்வமாக உறுதிப்படுத்தப்படவில்லை.",
    checked: "சரிபார்த்த நாள்",
  },
};

const LOCALES = { en: "en-GB", si: "si-LK", ta: "ta-LK" };
const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
let lang = ["en", "si", "ta"].includes(params.get("lang")) ? params.get("lang") : "en";
let data;

function todayIso() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function nameOf(h) {
  return h[`name_${lang}`] || h.name_en;
}

function render() {
  const t = TEXT[lang];
  document.documentElement.lang = lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const value = t[el.dataset.i18n];
    if (typeof value === "string") el.textContent = value;
  });
  document.querySelectorAll("[data-lang]").forEach((b) => {
    b.setAttribute("aria-pressed", String(b.dataset.lang === lang));
  });

  const year = Number($("year").value);
  const y = data.years.find((x) => x.year === year);
  const today = todayIso();
  const fmt = new Intl.DateTimeFormat(LOCALES[lang], {
    weekday: "short",
    day: "numeric",
    month: "short",
    timeZone: "UTC",
  });

  const status = $("status");
  status.hidden = y.status === "official";
  status.textContent = t.provisional;

  $("rows").replaceChildren(
    ...y.holidays.map((h) => {
      const tr = document.createElement("tr");
      if (h.poya) tr.className = "poya";
      if (h.date < today) tr.classList.add("past");
      const cells = [
        fmt.format(new Date(`${h.date}T00:00:00Z`)),
        nameOf(h),
        ...["public", "bank", "mercantile"].map((k) => (h.types.includes(k) ? "✓" : "")),
      ];
      cells.forEach((text, i) => {
        const td = document.createElement("td");
        td.textContent = text;
        if (i === 0) td.className = "date";
        tr.append(td);
      });
      return tr;
    }),
  );

  const upcoming = data.years.flatMap((x) => x.holidays).find((h) => h.date >= today);
  if (upcoming) {
    const days = Math.round((Date.parse(upcoming.date) - Date.parse(today)) / 86400000);
    $("next").textContent = t.next(nameOf(upcoming), days);
  }

  $("sources").replaceChildren(
    ...y.sources.map((s) => {
      const li = document.createElement("li");
      const a = document.createElement("a");
      a.href = s.url;
      a.textContent = s.title;
      a.rel = "noopener";
      li.append(a, ` (${t.checked} ${y.checked_on})`);
      return li;
    }),
  );

  const base = new URL("api/v1/", location.href);
  const feed = new URL("all.ics", base);
  const webcal = feed.href.replace(/^https?:/, "webcal:");
  $("google").href = `https://calendar.google.com/calendar/r?cid=${encodeURIComponent(webcal)}`;
  $("apple").href = webcal;
  $("outlook").href =
    `https://outlook.live.com/calendar/0/addfromweb?url=${encodeURIComponent(feed.href)}&name=${encodeURIComponent("Sri Lanka holidays")}`;
  $("ics").href = new URL(`${year}.ics`, base).href;
  $("csv").href = new URL(`${year}.csv`, base).href;
  $("json").href = new URL(`${year}.json`, base).href;
}

async function main() {
  data = await (await fetch("data.json")).json();
  const select = $("year");
  const current = new Date().getFullYear();
  for (const y of data.years) select.append(new Option(String(y.year), String(y.year)));
  const wanted = Number(params.get("year"));
  select.value = String(
    data.years.some((y) => y.year === wanted)
      ? wanted
      : data.years.some((y) => y.year === current)
        ? current
        : data.years.at(-1).year,
  );
  select.addEventListener("change", render);
  document.querySelectorAll("[data-lang]").forEach((b) =>
    b.addEventListener("click", () => {
      lang = b.dataset.lang;
      render();
    }),
  );
  render();
}

main();
