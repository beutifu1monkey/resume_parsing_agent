from typing import Literal
from pydantic import BaseModel, Field


class CandidateInfo(BaseModel):
    name: str = ""
    phone: str = ""
    email: str = ""
    location: str = ""
    total_years_experience: float | None = None


class EducationItem(BaseModel):
    school: str = ""
    degree: str = ""
    major: str = ""
    start_date: str = ""
    end_date: str = ""


class WorkItem(BaseModel):
    company: str = ""
    title: str = ""
    start_date: str = ""
    end_date: str = ""
    responsibilities: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    name: str = ""
    role: str = ""
    tech_stack: list[str] = Field(default_factory=list)
    description: str = ""
    highlights: list[str] = Field(default_factory=list)


class ResumeStructured(BaseModel):
    candidate: CandidateInfo
    skills: list[str] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    work_experience: list[WorkItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    summary: str = ""


class MatchResult(BaseModel):
    score: int = Field(ge=0, le=100)
    verdict: Literal["strong_match", "medium_match", "weak_match"]
    strengths: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    suggestion: str = ""


class ParseOutput(BaseModel):
    source_file: str
    parsed: ResumeStructured
    job_match: MatchResult | None = None
