"""বিদেশে চাকরির সেফটি চেক — রিক্রুটিং এজেন্সি ও ডিমান্ড লেটারের লাল পতাকা + যাচাইয়ের গাইড।
এজেন্সির লাইসেন্স সত্যিই বৈধ কিনা আমরা নিশ্চিত করি না; সেটা oep.gov.bd/agencies-এ নিজে মিলিয়ে নিতে গাইড করি।"""
import re
from typing import List, Optional

OEP_LINK = "https://oep.gov.bd/agencies"
_RL = re.compile(r"\bRL[\s\-:]*0*(\d{1,5})\b", re.I)

_RULES = [
    ("visit_visa_work", "high", 35, r"(ভিজিট\s*ভিসা|visit\s*visa|tourist\s*visa|ট্যুরিস্ট\s*ভিসা)",
     "কাজের নাম করে ভিজিট/ট্যুরিস্ট ভিসা দিলে বিদেশে আপনি অবৈধ শ্রমিক হয়ে যেতে পারেন।"),
    ("free_visa", "high", 30, r"(ফ্রি\s*ভিসা|free\s*visa|আজাদ\s*ভিসা)",
     "'ফ্রি ভিসা' সাধারণত নির্দিষ্ট নিয়োগকর্তা ছাড়া ভিসা — শ্রমিকের জন্য ঝুঁকিপূর্ণ।"),
    ("cash_individual", "high", 35, r"(ক্যাশ|নগদ\s*টাকা|হাতে\s*হাতে|বিকাশ|নগদে|bkash|nagad|personal\s*account)[^\n]{0,40}(দিতে|জমা|পাঠা|দিন|pay|send|deposit)",
     "ব্যক্তির হাতে বা ব্যক্তিগত মোবাইল নম্বরে টাকা দেবেন না। ব্যাংকের মাধ্যমে দিন এবং অফিসিয়াল রসিদ নিন।"),
    ("no_receipt", "medium", 20, r"(রসিদ\s*(লাগবে\s*না|দেওয়া\s*হবে\s*না|ছাড়া)|no\s*receipt)",
     "টাকা নিয়ে রসিদ না দেওয়া মানে পরে প্রমাণ থাকবে না।"),
    ("guaranteed_abroad", "high", 25, r"(১০০\s*%?\s*(নিশ্চিত|গ্যারান্টি)|গ্যারান্টি\s*সহ|guaranteed|নিশ্চিত\s*ভিসা)",
     "ভিসা/চাকরির 'গ্যারান্টি' দেওয়া বিশ্বাসযোগ্য নয়।"),
    ("chat_only", "medium", 20, r"(telegram|টেলিগ্রাম|whats\s*app|হোয়াটস|imo|ইমো|facebook\s*messenger)",
     "শুধু চ্যাট অ্যাপে কথা — অফিসের ঠিকানা ও লাইসেন্স নম্বর চেয়ে নিন।"),
    ("scam_center_region", "high", 35, r"(থাইল্যান্ড|মিয়ানমার|কম্বোডিয়া|লাওস|myawaddy|cambodia|thailand|myanmar|laos)[^\n]{0,80}(ডাটা\s*এন্ট্রি|অনলাইন\s*অপারেটর|কল\s*সেন্টার|customer\s*service|data\s*entry|online\s*operator)",
     "এই অঞ্চলে অনলাইন/ডাটা এন্ট্রি চাকরির নামে মানুষকে স্ক্যাম সেন্টারে আটকে রাখার ঘটনা ঘটেছে। যাওয়ার আগে অবশ্যই যাচাই করুন।"),
    ("high_salary_no_skill", "medium", 15, r"(অভিজ্ঞতা\s*(ছাড়া|লাগবে\s*না)|no\s*experience)[^\n]{0,60}(\$\s*\d{3,}|\d{2,3}\s*,?\s*\d{3}\s*(টাকা|tk|bdt)|রিয়াল|দিরহাম|ringgit|riyal|dirham)",
     "অভিজ্ঞতা ছাড়াই অস্বাভাবিক বেশি বেতনের লোভ।"),
]

CHECKLIST = [
    "এজেন্সির RL (রিক্রুটিং লাইসেন্স) নম্বর চেয়ে নিন এবং oep.gov.bd/agencies-এ নাম ও নম্বর মেলান।",
    "নিয়োগকারী কোম্পানির নাম, ডিমান্ড লেটার ও ভিসার ধরন (ওয়ার্ক ভিসা) লিখিতভাবে নিন।",
    "চুক্তিপত্রে বেতন, কাজের ধরন, কর্মঘণ্টা ও থাকা-খাওয়ার শর্ত আছে কিনা দেখুন — পড়ে বুঝে সই করুন।",
    "সরকার নির্ধারিত অভিবাসন খরচের বেশি চাইলে তা অনুমোদিত রেট কিনা BMET/জেলা কর্মসংস্থান ও জনশক্তি অফিসে জেনে নিন।",
    "টাকা দিলে শুধু ব্যাংক/অনুমোদিত মাধ্যমে দিন এবং এজেন্সির নামে অফিসিয়াল রসিদ নিন।",
    "বিদেশে যাওয়ার আগে BMET-এর রেজিস্ট্রেশন ও স্মার্ট কার্ড/ক্লিয়ারেন্স হয়েছে কিনা নিশ্চিত হোন।",
]


def check(agency_name: Optional[str], rl_number: Optional[str], text: Optional[str], country: Optional[str]) -> dict:
    blob = " ".join(x for x in (agency_name, rl_number, text, country) if x)
    flags: List[dict] = []
    for rid, level, weight, pattern, msg in _RULES:
        m = re.search(pattern, blob, re.I)
        if m:
            flags.append({"id": rid, "level": level, "weight": weight, "message": msg, "evidence": m.group(0)[:80]})

    rl_norm = None
    rl_src = " ".join(x for x in (rl_number, text) if x)
    m = _RL.search(rl_src or "")
    if m:
        rl_norm = f"RL-{int(m.group(1))}"
    else:
        flags.append({"id": "no_rl", "level": "high", "weight": 35,
                      "message": "বৈধ RL (রিক্রুটিং লাইসেন্স) নম্বর পাওয়া যায়নি। লাইসেন্সবিহীন এজেন্ট/দালালের মাধ্যমে যাবেন না।",
                      "evidence": None})

    score = min(100, sum(f["weight"] for f in flags))
    highs = sum(1 for f in flags if f["level"] == "high")
    if score >= 55 or highs >= 2:
        verdict, label = "high_risk", "উচ্চ ঝুঁকি — টাকা দেওয়ার আগে থামুন ও যাচাই করুন"
    elif score >= 20 or highs == 1:
        verdict, label = "caution", "সতর্ক থাকুন — যাচাই শেষ না হওয়া পর্যন্ত টাকা দেবেন না"
    else:
        verdict, label = "no_red_flags_found", "কোনো স্পষ্ট লাল পতাকা মেলেনি — তবুও লাইসেন্স নিজে যাচাই করুন"
    return {
        "risk_score": score, "verdict": verdict, "verdict_label": label, "flags": flags,
        "rl_number": rl_norm, "verify_link": OEP_LINK,
        "verify_note": "RL নম্বরটি আসলে কার, লাইসেন্স চালু আছে কিনা — এটা আমরা নিশ্চিত করি না। উপরের লিংকে নিজে মিলিয়ে নিন।",
        "checklist": CHECKLIST,
        "disclaimer": "এটা স্বয়ংক্রিয় সতর্কতা। কোনো এজেন্সিকে বৈধ বা অবৈধ ঘোষণা করে না।",
    }
