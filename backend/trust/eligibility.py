"""
যোগ্যতা ইঞ্জিন — প্রোফাইল বনাম সার্কুলারের শর্ত।

নিয়ম হার্ডকোড করা নেই: প্রতিটা সার্কুলারের নিজের শর্ত (max_age, শিক্ষা, কোটা ইত্যাদি) ইনপুট হিসেবে আসে
(হাতে দেওয়া বা AI দিয়ে সার্কুলার থেকে বের করা)। ইঞ্জিন শুধু হিসাব করে ও কারণ বলে।
শর্ত না জানা থাকলে "অজানা" বলে — আন্দাজে "যোগ্য" বলে না।
"""
from datetime import date
from typing import Dict, List, Optional

EDU_ORDER = ["psc", "jsc", "ssc", "hsc", "diploma", "honours", "masters", "phd"]
EDU_LABEL = {"psc": "৫ম শ্রেণি", "jsc": "৮ম শ্রেণি", "ssc": "এসএসসি/সমমান", "hsc": "এইচএসসি/সমমান",
             "diploma": "ডিপ্লোমা", "honours": "স্নাতক (সম্মান/পাস)", "masters": "স্নাতকোত্তর", "phd": "পিএইচডি"}


def _add_years(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:  # ২৯ ফেব্রুয়ারি
        return d.replace(year=d.year + years, day=28)


def age_on(dob: date, on: date) -> Dict[str, int]:
    years = on.year - dob.year - ((on.month, on.day) < (dob.month, dob.day))
    anchor = _add_years(dob, years)
    months = (on.year - anchor.year) * 12 + on.month - anchor.month - (on.day < anchor.day)
    month_anchor_year = anchor.year + (anchor.month - 1 + months) // 12
    month_anchor_month = (anchor.month - 1 + months) % 12 + 1
    try:
        m_anchor = date(month_anchor_year, month_anchor_month, anchor.day)
    except ValueError:
        m_anchor = date(month_anchor_year, month_anchor_month, 28)
    return {"years": years, "months": months, "days": (on - m_anchor).days}


def last_eligible_day(dob: date, max_age: int) -> date:
    """শেষ যে দিনে বয়স ঠিক max_age বছর (0 মাস 0 দিন) — 'বয়স max_age-এর বেশি হবে না' ধরে।"""
    return _add_years(dob, max_age)


def check(profile: dict, cond: dict, today: Optional[date] = None) -> dict:
    today = today or date.today()
    checks: List[dict] = []

    def add(key, status, message):
        checks.append({"key": key, "status": status, "message": message})  # pass / fail / unknown

    deadline: Optional[date] = cond.get("deadline")
    as_of: Optional[date] = cond.get("age_as_of") or deadline
    dob: Optional[date] = profile.get("dob")
    quota = profile.get("quota", "general")
    last_chance = None

    # --- বয়স ---
    max_age = cond.get("max_age")
    quota_ages: Dict[str, int] = cond.get("quota_max_age") or {}
    eff_max = quota_ages.get(quota, max_age)
    if eff_max is None:
        add("age", "unknown", "সার্কুলারে বয়সসীমা জানা নেই — সার্কুলার পড়ে নিশ্চিত হোন।")
    elif dob is None:
        add("age", "unknown", "আপনার জন্মতারিখ দেওয়া হয়নি।")
    elif as_of is None:
        add("age", "unknown", "বয়স গণনার তারিখ (সাধারণত আবেদনের শেষ তারিখ) জানা নেই।")
    else:
        a = age_on(dob, as_of)
        last_chance = last_eligible_day(dob, eff_max)
        ok = (a["years"], a["months"], a["days"]) <= (eff_max, 0, 0)
        txt = f"{as_of.isoformat()} তারিখে আপনার বয়স {a['years']} বছর {a['months']} মাস {a['days']} দিন; সীমা {eff_max} বছর"
        if quota != "general" and quota in quota_ages:
            txt += f" ({quota} কোটা)"
        add("age", "pass" if ok else "fail", txt + ("।" if ok else " — সীমা পেরিয়ে গেছে।"))

    # --- শিক্ষা ---
    min_edu = cond.get("min_education")
    edu = profile.get("education_level")
    if not min_edu:
        add("education", "unknown", "সার্কুলারে ন্যূনতম শিক্ষাগত যোগ্যতা জানা নেই।")
    elif not edu:
        add("education", "unknown", "আপনার শিক্ষাগত যোগ্যতা দেওয়া হয়নি।")
    else:
        ok = EDU_ORDER.index(edu) >= EDU_ORDER.index(min_edu)
        add("education", "pass" if ok else "fail",
            f"আপনার {EDU_LABEL[edu]}; চাই {EDU_LABEL[min_edu]} বা তার বেশি" + ("।" if ok else " — মিলছে না।"))

    # --- ফলাফল (CGPA) ---
    min_cgpa = cond.get("min_cgpa")
    if min_cgpa is not None:
        cg = profile.get("cgpa")
        if cg is None:
            add("cgpa", "unknown", f"ন্যূনতম CGPA {min_cgpa} চাওয়া হয়েছে; আপনার CGPA দেওয়া হয়নি।")
        else:
            add("cgpa", "pass" if cg >= min_cgpa else "fail", f"আপনার CGPA {cg}; চাই কমপক্ষে {min_cgpa}।")

    # --- লিঙ্গ ---
    g_req = cond.get("gender")
    if g_req and g_req != "any":
        g = profile.get("gender")
        if not g:
            add("gender", "unknown", "পদটি নির্দিষ্ট লিঙ্গের জন্য; আপনার লিঙ্গ দেওয়া হয়নি।")
        else:
            add("gender", "pass" if g == g_req else "fail", "লিঙ্গ শর্ত মিলেছে।" if g == g_req else "পদটি অন্য লিঙ্গের জন্য নির্ধারিত।")

    # --- জেলা ---
    dists = cond.get("districts")
    if dists:
        d = profile.get("district")
        if not d:
            add("district", "unknown", "জেলাভিত্তিক নিয়োগ; আপনার স্থায়ী জেলা দেওয়া হয়নি।")
        else:
            add("district", "pass" if d in dists else "fail", f"{d} জেলা " + ("তালিকায় আছে।" if d in dists else "তালিকায় নেই।"))

    # --- অভিজ্ঞতা ---
    min_exp = cond.get("min_experience_years")
    if min_exp:
        ex = profile.get("experience_years")
        if ex is None:
            add("experience", "unknown", f"কমপক্ষে {min_exp} বছরের অভিজ্ঞতা চাই; আপনার অভিজ্ঞতা দেওয়া হয়নি।")
        else:
            add("experience", "pass" if ex >= min_exp else "fail", f"আপনার অভিজ্ঞতা {ex} বছর; চাই {min_exp} বছর।")

    # --- সময় ---
    days_left = (deadline - today).days if deadline else None
    if deadline and days_left < 0:
        add("deadline", "fail", f"আবেদনের শেষ তারিখ ({deadline.isoformat()}) পেরিয়ে গেছে।")
    elif deadline:
        add("deadline", "pass", f"আবেদনের শেষ তারিখ {deadline.isoformat()} — আর {days_left} দিন।")

    fails = [c for c in checks if c["status"] == "fail"]
    unknown = [c for c in checks if c["status"] == "unknown"]
    if fails:
        status, label = "not_eligible", "আবেদনের যোগ্য নন (কমপক্ষে একটা শর্ত মিলছে না)"
    elif unknown:
        status, label = "unclear", "এখনই নিশ্চিত বলা যাচ্ছে না — কিছু তথ্য অজানা"
    else:
        status, label = "eligible", "শর্তগুলো অনুযায়ী আবেদনের যোগ্য"

    last_chance_info = None
    if last_chance:
        left = (last_chance - today).days
        last_chance_info = {
            "last_eligible_date": last_chance.isoformat(),
            "days_left": left,
            "message": (f"এই বয়সসীমার হিসাবে আপনার শেষ সুযোগের দিন {last_chance.isoformat()} — আর {left} দিন।"
                        if left >= 0 else f"এই বয়সসীমা আপনি {-left} দিন আগে পেরিয়েছেন।"),
        }
    return {
        "status": status, "status_label": label, "checks": checks, "last_chance": last_chance_info,
        "note": "চূড়ান্ত সিদ্ধান্তের আগে সার্কুলারের মূল লেখা ও কোটার নিয়ম নিজে মিলিয়ে নিন। এটা আইনি পরামর্শ নয়।",
    }
