"""
চাকরি যাচাই (Circular Shield) — নিয়ম-ভিত্তিক লাল-পতাকা বিশ্লেষণ।

গুরুত্বপূর্ণ নীতি: এটা কোনো সার্কুলারকে "নকল" বা "আসল" ঘোষণা করে না। শুধু দেখা যায় এমন ঝুঁকির লক্ষণ
দেখায়; verdict-এ কখনো "verified" আসে না। AI ছাড়াই চলে (দ্রুত, বিনামূল্যে, টেস্টযোগ্য)।
"""
import re
from dataclasses import dataclass
from typing import List, Optional
from urllib.parse import urlparse

# (id, শ্রেণি, ওজন, regex, বাংলা ব্যাখ্যা)
_RULES = [
    ("advance_fee", "high", 40,
     r"(আবেদন\s*ফি|রেজিস্ট্রেশন\s*ফি|প্রসেসিং\s*ফি|সিকিউরিটি\s*(ডিপোজিট|মানি)|টাকা\s*জমা|অগ্রিম\s*(টাকা|ফি)|"
     r"ভর্তি\s*ফি|ট্রেনিং\s*ফি|registration\s*fee|processing\s*fee|security\s*deposit|advance\s*(payment|fee)|deposit\s*required)",
     "আগাম টাকা/ফি চাওয়া হয়েছে। সরকারি ও নামী প্রতিষ্ঠান নিয়োগের আগে ব্যক্তিগত নম্বরে টাকা চায় না।"),
    ("mobile_money", "high", 35,
     r"(বিকাশ|নগদ|রকেট|bkash|nagad|rocket|upay)[^\n]{0,40}(পাঠা|সেন্ড|send|নম্বরে|number|০১[3-9]|01[3-9])",
     "মোবাইল ব্যাংকিং নম্বরে টাকা পাঠাতে বলা হয়েছে — প্রতারণার সবচেয়ে সাধারণ লক্ষণ।"),
    ("chat_only_contact", "high", 25,
     r"(telegram|টেলিগ্রাম|whats\s*app|হোয়াটস\s*অ্যাপ|হোয়াটসঅ্যাপ|t\.me/|wa\.me/)",
     "যোগাযোগ শুধু Telegram/WhatsApp-এ। প্রকৃত নিয়োগে অফিসিয়াল ইমেইল, ঠিকানা বা ওয়েবসাইট থাকে।"),
    ("guaranteed_job", "high", 30,
     r"(১০০\s*%?\s*চাকরি|চাকরি\s*নিশ্চিত|চাকরির\s*গ্যারান্টি|guaranteed\s*job|100%\s*job|job\s*guarantee|"
     r"ইন্টারভিউ\s*ছাড়াই|without\s*(an\s*)?interview|পরীক্ষা\s*ছাড়াই)",
     "চাকরির 'গ্যারান্টি' বা পরীক্ষা/ইন্টারভিউ ছাড়া নিয়োগের প্রতিশ্রুতি — বাস্তবে এমন হয় না।"),
    ("too_good_salary", "medium", 15,
     r"(বেতন\s*[:\-]?\s*(৫০|৬০|৭০|৮০|৯০|১০০)\s*,?\s*০*০?০?\s*(টাকা|/-)?[^\n]{0,30}(অভিজ্ঞতা\s*লাগবে\s*না|অভিজ্ঞতা\s*প্রয়োজন\s*নেই)|"
     r"no\s*experience[^\n]{0,40}(\$\s*\d{3,}|\d{2,3}\s*,?\d{3}\s*(tk|taka|bdt))|ঘরে\s*বসে\s*(আয়|ইনকাম)|work\s*from\s*home[^\n]{0,30}earn)",
     "অভিজ্ঞতা ছাড়াই অস্বাভাবিক বেশি আয়ের লোভ দেখানো হয়েছে।"),
    ("urgency", "medium", 12,
     r"(আজই|এখনই|দ্রুত|সীমিত\s*(সিট|পদ)|শেষ\s*সুযোগ|limited\s*(seats|slots|positions)|apply\s*(now|today)|hurry|urgent(ly)?\s*hiring)",
     "তাড়াহুড়ো করানোর ভাষা — যাচাই করার সময় না দেওয়া প্রতারণার কৌশল।"),
    ("personal_docs_early", "medium", 15,
     r"(এনআইডি|NID|পাসপোর্ট|passport|ব্যাংক\s*(একাউন্ট|অ্যাকাউন্ট)|bank\s*account|কার্ড\s*নম্বর|OTP|ওটিপি)[^\n]{0,40}(পাঠা|দিন|send|share|submit)",
     "আবেদনের শুরুতেই NID/পাসপোর্ট/ব্যাংক তথ্য/OTP চাওয়া হয়েছে। এগুলো কাউকে পাঠাবেন না।"),
    ("visa_fee_overseas", "high", 30,
     r"(ভিসা\s*(ফি|চার্জ)|visa\s*(fee|charge)|মেডিকেল\s*(ফি|খরচ)[^\n]{0,30}(দিতে|জমা)|ওয়ার্ক\s*পারমিট\s*ফি)",
     "ভিসা/মেডিকেল বাবদ আগাম টাকা — বিদেশে চাকরির প্রতারণার বড় লক্ষণ। 'বিদেশে চাকরি সেফটি চেক' দেখুন।"),
]

_URL_RE = re.compile(r"(https?://[^\s)>\]]+|www\.[^\s)>\]]+)", re.I)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@([A-Za-z0-9.\-]+\.[A-Za-z]{2,})")
_PHONE_RE = re.compile(r"(?:\+?88)?01[3-9]\d{8}")

_FREE_MAIL = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "proton.me", "protonmail.com", "mail.com"}
_SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "is.gd", "rb.gy", "shorturl.at"}
_RISKY_TLDS = {"xyz", "top", "click", "site", "online", "shop", "work", "buzz", "live", "icu", "cfd"}
_GOVT_HINT = re.compile(r"(গণপ্রজাতন্ত্রী|সরকারি|মন্ত্রণালয়|অধিদপ্তর|বিপিএসসি|BPSC|পিএসসি|কমিশন|সচিবালয়|government|ministry|directorate)", re.I)
_BANK_HINT = re.compile(r"(ব্যাংক|bank)", re.I)


@dataclass
class Flag:
    id: str
    level: str  # high / medium / low
    weight: int
    message: str
    evidence: Optional[str] = None


def _host(url: str) -> str:
    u = url if url.lower().startswith("http") else "http://" + url
    return (urlparse(u).hostname or "").lower().removeprefix("www.")


def analyze_text(text: str, source_url: Optional[str] = None) -> dict:
    text = (text or "").strip()
    flags: List[Flag] = []
    low = text.lower()

    for rid, level, weight, pattern, msg in _RULES:
        m = re.search(pattern, text, re.I)
        if m:
            flags.append(Flag(rid, level, weight, msg, m.group(0)[:80]))

    urls = _URL_RE.findall(text) + ([source_url] if source_url else [])
    hosts = [_host(u) for u in urls if u]
    emails = [e.lower() for e in _EMAIL_RE.findall(text)]
    govt_claim = bool(_GOVT_HINT.search(text))

    for h in hosts:
        if h in _SHORTENERS:
            flags.append(Flag("short_link", "medium", 15, "শর্টেন করা লিংক আছে — আসল গন্তব্য লুকানো থাকে।", h))
            break
    for h in hosts:
        tld = h.rsplit(".", 1)[-1] if "." in h else ""
        if tld in _RISKY_TLDS:
            flags.append(Flag("risky_tld", "medium", 12, f"ওয়েবসাইটের ডোমেইন (.{tld}) প্রতারণায় বেশি দেখা যায়।", h))
            break
    if govt_claim:
        non_gov = [h for h in hosts if h and not (h.endswith(".gov.bd") or h.endswith(".mil.bd") or h.endswith(".edu.bd") or h.endswith(".ac.bd"))]
        if non_gov or not hosts:
            flags.append(Flag("govt_domain_mismatch", "high", 30,
                              "সরকারি প্রতিষ্ঠানের নামে বিজ্ঞপ্তি, কিন্তু লিংক/ঠিকানা .gov.bd নয় (বা কোনো অফিসিয়াল লিংক নেই)।",
                              (non_gov or ["কোনো .gov.bd লিংক নেই"])[0]))
    if emails:
        if any(e in _FREE_MAIL for e in emails) and (govt_claim or _BANK_HINT.search(text)):
            flags.append(Flag("free_mail_official", "medium", 18,
                              "সরকারি/ব্যাংকের নামে নিয়োগ অথচ যোগাযোগ Gmail/Yahoo-র মতো ফ্রি ইমেইলে।", emails[0]))
    if not emails and not hosts and _PHONE_RE.search(text):
        flags.append(Flag("phone_only", "medium", 12, "শুধু মোবাইল নম্বর আছে; ইমেইল বা ওয়েবসাইট নেই।"))
    if not re.search(r"(স্মারক|memo|ref(erence)?\s*no|রেফারেন্স)", low, re.I) and govt_claim:
        flags.append(Flag("no_memo", "low", 8, "সরকারি বিজ্ঞপ্তিতে সাধারণত স্মারক নম্বর ও তারিখ থাকে; এখানে পাওয়া যায়নি।"))
    if not re.search(r"(শেষ\s*তারিখ|আবেদনের\s*শেষ|deadline|last\s*date|closing)", low, re.I) and len(text) > 40:
        flags.append(Flag("no_deadline", "low", 5, "আবেদনের শেষ তারিখ উল্লেখ নেই।"))

    score = min(100, sum(f.weight for f in flags))
    highs = sum(1 for f in flags if f.level == "high")
    if score >= 55 or highs >= 2:
        verdict, label = "high_risk", "উচ্চ ঝুঁকি — টাকা বা ব্যক্তিগত তথ্য দেওয়ার আগে অবশ্যই যাচাই করুন"
    elif score >= 20 or highs == 1:
        verdict, label = "caution", "সতর্ক থাকুন — কিছু লক্ষণ মিলেছে, আরও যাচাই দরকার"
    else:
        verdict, label = "no_red_flags_found", "কোনো স্পষ্ট লাল পতাকা পাওয়া যায়নি — তবে এটা আসল হওয়ার প্রমাণ নয়"

    return {
        "risk_score": score,
        "verdict": verdict,
        "verdict_label": label,
        "flags": [f.__dict__ for f in flags],
        "extracted": {"links": sorted(set(hosts)), "emails": sorted(set(emails)), "phones": sorted(set(_PHONE_RE.findall(text)))},
        "disclaimer": "এই ফলাফল স্বয়ংক্রিয় অনুমান। এটা কোনো বিজ্ঞপ্তিকে 'নকল' বা 'আসল' প্রমাণ করে না।",
        "verify_steps": verify_steps(govt_claim),
    }


def verify_steps(govt: bool) -> list:
    steps = [
        {"text": "প্রতিষ্ঠানের অফিসিয়াল ওয়েবসাইটে নিজে টাইপ করে গিয়ে একই বিজ্ঞপ্তি আছে কিনা দেখুন।", "link": None},
        {"text": "কোনো নম্বরে টাকা পাঠানোর আগে অফিসের ল্যান্ডলাইনে ফোন করে নিশ্চিত হোন।", "link": None},
        {"text": "NID, পাসপোর্ট, ব্যাংক তথ্য বা OTP কাউকে দেবেন না।", "link": None},
    ]
    if govt:
        steps.insert(1, {"text": "সরকারি নিয়োগ বিজ্ঞপ্তির জন্য BPSC-র অফিসিয়াল সাইট দেখুন।", "link": "https://bpsc.gov.bd"})
        steps.insert(2, {"text": "বাংলাদেশ সরকারের চাকরির ডেটাবেজ/পোর্টাল (teletalk সহ) থেকে আবেদন করুন।", "link": "https://alljobs.teletalk.com.bd"})
    return steps
