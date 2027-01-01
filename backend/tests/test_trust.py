"""চাকরি যাচাই / যোগ্যতা ইঞ্জিন / বিদেশে সেফটি চেক টেস্ট।"""
from datetime import date

from trust import eligibility

SCAM = ("জরুরি নিয়োগ! সরকারি অফিসে ১০০% চাকরি নিশ্চিত। আবেদন ফি ৫০০ টাকা বিকাশ নম্বরে পাঠান 01712345678। "
        "যোগাযোগ: Telegram t.me/jobs24 আজই আবেদন করুন।")
REAL = ("গণপ্রজাতন্ত্রী বাংলাদেশ সরকার। স্মারক নং ৮০.০০.০০০০.১২৩। আবেদনের শেষ তারিখ ৩০ জানুয়ারি ২০২৭। "
        "আবেদন করুন https://bpsc.gov.bd এ। সহকারী কমিশনার পদে নিয়োগ।")


def test_shield_flags_scam_high_risk(client):
    d = client.post("/api/shield/analyze", json={"text": SCAM}).json()
    ids = {f["id"] for f in d["flags"]}
    assert {"advance_fee", "mobile_money", "chat_only_contact", "guaranteed_job"} <= ids
    assert d["verdict"] == "high_risk" and d["risk_score"] >= 55


def test_shield_clean_circular_never_claims_verified(client):
    d = client.post("/api/shield/analyze", json={"text": REAL}).json()
    assert d["verdict"] == "no_red_flags_found"
    assert "verified" not in d["verdict"]
    assert "প্রমাণ নয়" in d["verdict_label"] and d["disclaimer"]


def test_shield_govt_claim_with_non_gov_domain(client):
    t = "সরকারি মন্ত্রণালয়ে নিয়োগ। আবেদন: https://govt-jobs24.xyz/apply শেষ তারিখ ১০ মার্চ"
    d = client.post("/api/shield/analyze", json={"text": t}).json()
    ids = {f["id"] for f in d["flags"]}
    assert "govt_domain_mismatch" in ids and "risky_tld" in ids
    assert any(s["link"] == "https://bpsc.gov.bd" for s in d["verify_steps"])


def test_shield_free_mail_for_bank(client):
    d = client.post("/api/shield/analyze", json={"text": "ব্যাংকে নিয়োগ, CV পাঠান hr.bankjob@gmail.com শেষ তারিখ ১০ মার্চ"}).json()
    assert "free_mail_official" in {f["id"] for f in d["flags"]}


def test_shield_rejects_too_short(client):
    assert client.post("/api/shield/analyze", json={"text": "hi"}).status_code == 422


# ---------- eligibility ----------

def test_age_on_exact():
    assert eligibility.age_on(date(1996, 5, 10), date(2027, 5, 10)) == {"years": 31, "months": 0, "days": 0}
    assert eligibility.age_on(date(1996, 5, 10), date(2027, 5, 9)) == {"years": 30, "months": 11, "days": 29}
    assert eligibility.last_eligible_day(date(2000, 2, 29), 30) == date(2030, 2, 28)


def _body(dob, max_age=30, **extra):
    cond = {"max_age": max_age, "deadline": "2027-03-01", "min_education": "honours"}
    cond.update(extra.pop("cond", {}))
    prof = {"dob": dob, "education_level": "honours", "quota": "general"}
    prof.update(extra)
    return {"profile": prof, "conditions": cond, "today": "2027-01-01"}


def test_eligible_and_last_chance(client):
    d = client.post("/api/eligibility/check", json=_body("1998-06-15")).json()
    assert d["status"] == "eligible"
    assert d["last_chance"]["last_eligible_date"] == "2028-06-15"
    assert d["last_chance"]["days_left"] > 0


def test_age_exceeded(client):
    d = client.post("/api/eligibility/check", json=_body("1995-01-10")).json()
    assert d["status"] == "not_eligible"
    assert next(c for c in d["checks"] if c["key"] == "age")["status"] == "fail"
    assert d["last_chance"]["days_left"] < 0


def test_quota_extends_age_limit(client):
    b = _body("1995-06-10", quota="freedom_fighter", cond={"quota_max_age": {"freedom_fighter": 32}})
    d = client.post("/api/eligibility/check", json=b).json()
    assert d["status"] == "eligible"


def test_unknown_conditions_not_guessed_eligible(client):
    b = {"profile": {"dob": "1999-01-01"}, "conditions": {}, "today": "2027-01-01"}
    d = client.post("/api/eligibility/check", json=b).json()
    assert d["status"] == "unclear"


def test_education_deadline_and_gender_fail(client):
    b = _body("1999-01-01", education_level="hsc", gender="male", cond={"gender": "female", "deadline": "2026-12-01"})
    d = client.post("/api/eligibility/check", json=b).json()
    keys = {c["key"]: c["status"] for c in d["checks"]}
    assert d["status"] == "not_eligible"
    assert keys["education"] == "fail" and keys["gender"] == "fail" and keys["deadline"] == "fail"


def test_extract_uses_ai_and_flags_review(client, fake):
    ai = fake({"info_sufficient": True, "max_age": 30, "min_education": "honours", "min_cgpa": None,
               "gender": "any", "min_experience_years": None, "deadline": "2027-02-01", "notes": "ঠিক আছে"})
    d = client.post("/api/eligibility/extract", json={"text": "সহকারী পদ, স্নাতক, বয়স ৩০ বছর, শেষ তারিখ ০১/০২/২০২৭"}).json()
    assert d["max_age"] == 30 and d["needs_user_review"] is True
    assert "আন্দাজ কোরো না" in ai.calls[0]["messages"][0]["content"]


# ---------- overseas ----------

def test_overseas_high_risk(client):
    r = client.post("/api/overseas/check", json={
        "text": "ভিজিট ভিসায় দুবাই কাজ, ক্যাশ টাকা হাতে হাতে দিতে হবে, রসিদ লাগবে না, WhatsApp এ যোগাযোগ"})
    d = r.json()
    ids = {f["id"] for f in d["flags"]}
    assert d["verdict"] == "high_risk" and {"visit_visa_work", "cash_individual", "no_rl"} <= ids
    assert d["verify_link"] == "https://oep.gov.bd/agencies"


def test_overseas_rl_normalised_and_checklist(client):
    d = client.post("/api/overseas/check", json={"agency_name": "ABC Overseas", "rl_number": "rl - 0123",
                                                  "text": "মালয়েশিয়া, কারখানার কাজ, ওয়ার্ক ভিসা"}).json()
    assert d["rl_number"] == "RL-123" and "no_rl" not in {f["id"] for f in d["flags"]}
    assert len(d["checklist"]) >= 5 and "নিশ্চিত করি না" in d["verify_note"]


def test_overseas_scam_center_warning(client):
    d = client.post("/api/overseas/check", json={"text": "থাইল্যান্ডে ডাটা এন্ট্রি চাকরি, RL-55", "country": "Thailand"}).json()
    assert "scam_center_region" in {f["id"] for f in d["flags"]}
