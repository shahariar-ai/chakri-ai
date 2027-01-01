"""বিশ্বস্ত চাকরি কো-পাইলট API: /api/shield, /api/eligibility, /api/overseas"""
from datetime import date
from typing import Dict, List, Literal, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ai_json import call_json
from trust import eligibility, overseas, shield

router = APIRouter(tags=["Trust Copilot"])

EduLevel = Literal["psc", "jsc", "ssc", "hsc", "diploma", "honours", "masters", "phd"]


class ShieldRequest(BaseModel):
    text: str = Field(..., min_length=5, max_length=12000)
    source_url: Optional[str] = Field(None, max_length=500)


@router.post("/api/shield/analyze")
def shield_analyze(req: ShieldRequest):
    return shield.analyze_text(req.text, req.source_url)


class Profile(BaseModel):
    dob: Optional[date] = None
    quota: str = "general"  # general / freedom_fighter / disabled / ethnic_minority ...
    gender: Optional[Literal["male", "female", "other"]] = None
    education_level: Optional[EduLevel] = None
    cgpa: Optional[float] = Field(None, ge=0, le=5)
    district: Optional[str] = None
    experience_years: Optional[float] = Field(None, ge=0, le=60)


class Conditions(BaseModel):
    max_age: Optional[int] = Field(None, ge=14, le=70)
    quota_max_age: Dict[str, int] = {}
    age_as_of: Optional[date] = None
    min_education: Optional[EduLevel] = None
    min_cgpa: Optional[float] = Field(None, ge=0, le=5)
    gender: Optional[Literal["male", "female", "any"]] = None
    districts: List[str] = []
    min_experience_years: Optional[float] = Field(None, ge=0, le=60)
    deadline: Optional[date] = None


class EligibilityRequest(BaseModel):
    profile: Profile
    conditions: Conditions
    today: Optional[date] = None  # টেস্টের জন্য; না দিলে আজকের তারিখ


@router.post("/api/eligibility/check")
def eligibility_check(req: EligibilityRequest):
    return eligibility.check(req.profile.model_dump(), req.conditions.model_dump(), req.today)


class ExtractRequest(BaseModel):
    text: str = Field(..., min_length=20, max_length=12000)


_EXTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "info_sufficient": {"type": "boolean"},
        "max_age": {"type": ["integer", "null"]},
        "min_education": {"type": ["string", "null"], "enum": ["psc", "jsc", "ssc", "hsc", "diploma", "honours", "masters", "phd", None]},
        "min_cgpa": {"type": ["number", "null"]},
        "gender": {"type": ["string", "null"], "enum": ["male", "female", "any", None]},
        "min_experience_years": {"type": ["number", "null"]},
        "deadline": {"type": ["string", "null"], "description": "YYYY-MM-DD"},
        "notes": {"type": "string"},
    },
    "required": ["info_sufficient", "max_age", "min_education", "min_cgpa", "gender", "min_experience_years", "deadline", "notes"],
    "additionalProperties": False,
}


@router.post("/api/eligibility/extract")
def eligibility_extract(req: ExtractRequest):
    """সার্কুলারের লেখা থেকে শর্ত বের করে (AI)। লেখায় না থাকলে null — আন্দাজ করে না। ব্যবহারকারীকে যাচাই করতে দেখানো উচিত।"""
    prompt = f"""নিচের চাকরির সার্কুলার থেকে আবেদনের শর্ত বের করো। শুধু লেখায় স্পষ্টভাবে যা আছে তাই দাও;
যা নেই বা অস্পষ্ট তা null রাখো — আন্দাজ কোরো না। তারিখ YYYY-MM-DD (বাংলা সংখ্যা ইংরেজিতে বদলে)।
শিক্ষা কোড: psc, jsc, ssc, hsc, diploma, honours (স্নাতক), masters, phd।
যথেষ্ট তথ্য না থাকলে info_sufficient=false। notes-এ বাংলায় এক-দুই লাইনে কী বোঝা গেল/গেল না লেখো।

সার্কুলার:
{req.text}"""
    data = call_json(prompt, _EXTRACT_SCHEMA, max_tokens=800)
    data["needs_user_review"] = True
    return data


class OverseasRequest(BaseModel):
    agency_name: Optional[str] = Field(None, max_length=200)
    rl_number: Optional[str] = Field(None, max_length=50)
    text: Optional[str] = Field(None, max_length=8000, description="অফার/ডিমান্ড লেটার/মেসেজের লেখা")
    country: Optional[str] = Field(None, max_length=60)


@router.post("/api/overseas/check")
def overseas_check(req: OverseasRequest):
    return overseas.check(req.agency_name, req.rl_number, req.text, req.country)
