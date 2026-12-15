from datetime import datetime
import re
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, EmailStr, Field, field_validator


def strip_if_str(value: object) -> object:
    if isinstance(value, str):
        return value.strip()
    return value


def normalize_honeypot(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def validate_and_normalize_email(value: str) -> str:
    normalized = value.lower()
    if len(normalized) > 254:
        raise ValueError("Email must be at most 254 characters.")
    return normalized


TrimmedStr = Annotated[str, BeforeValidator(strip_if_str)]
NormalizedEmail = Annotated[
    EmailStr,
    BeforeValidator(strip_if_str),
    AfterValidator(validate_and_normalize_email),
]

DepartmentOption = Literal[
    "Computer Science & Engineering",
    "Information Technology",
    "CSE (AI & Machine Learning)",
    "CSE (Data Science)",
    "Electronics & Telecommunication",
    "Mechanical Engineering",
    "Civil Engineering",
    "Other",
]

YearOption = Literal[
    "First Year",
    "Second Year",
    "Third Year",
    "Final Year",
]

InterestOption = Literal[
    "Web Development",
    "AI & ML",
    "Android Development",
    "Cloud Computing",
    "Open Source",
    "Problem Solving",
]

DomainOption = Literal[
    "Technical",
    "Design",
    "Content & Social Media",
    "Event Management",
    "Marketing & Outreach",
    "Community Management",
]

PHONE_REGEX = re.compile(r"^[0-9]{10}$")


class RegistrationCreate(BaseModel):
    fullname: TrimmedStr = Field(min_length=2, max_length=100)
    email: NormalizedEmail
    phone: TrimmedStr
    department: Annotated[DepartmentOption, BeforeValidator(strip_if_str)]
    year: Annotated[YearOption, BeforeValidator(strip_if_str)]
    interests: list[Annotated[InterestOption, BeforeValidator(strip_if_str)]]
    reason: TrimmedStr = Field(min_length=10, max_length=2000)
    website: Annotated[str, BeforeValidator(normalize_honeypot)] = ""

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        if not PHONE_REGEX.fullmatch(value):
            raise ValueError("Phone number must be exactly 10 digits.")
        return value

    @field_validator("interests")
    @classmethod
    def validate_interests(cls, values: list[InterestOption]) -> list[InterestOption]:
        deduped = list(dict.fromkeys(values))
        if not deduped:
            raise ValueError("Please select at least one technical interest.")
        return deduped


class RegistrationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    fullname: str
    email: str
    department: str
    year: str
    interests: list[str]
    created_at: datetime
    message: str = "Registration submitted successfully."


class RegistrationAdminItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    fullname: str
    email: str
    phone: str
    department: str
    year: str
    interests: list[str]
    reason: str
    created_at: datetime


class TeamApplicationCreate(BaseModel):
    name: TrimmedStr = Field(min_length=2, max_length=100)
    email: NormalizedEmail
    year: Annotated[YearOption, BeforeValidator(strip_if_str)]
    domain: Annotated[DomainOption, BeforeValidator(strip_if_str)]
    reason: TrimmedStr = Field(min_length=10, max_length=2000)
    website: Annotated[str, BeforeValidator(normalize_honeypot)] = ""


class TeamApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    year: str
    domain: str
    created_at: datetime
    message: str = "Team application submitted successfully."


class TeamApplicationAdminItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    year: str
    domain: str
    reason: str
    created_at: datetime
