"""Matching engine for the Government Scheme Finder.

Loads the curated scheme dataset (schemes.json) and evaluates a person's
profile against each scheme's rules. Every match explains, in plain words,
WHY it matched (which of the person's answers qualified them) and what
still has to be verified on the official portal.

Standard library only. No network access.
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SCHEMES_FILE = os.path.join(HERE, "schemes.json")

# Human-readable labels for profile flags, used in the "why it matched" text.
FLAG_LABELS = {
    "is_student": "you are a student",
    "is_farmer": "you are a farmer",
    "land_owning_farmer": "you own agricultural land in your name",
    "is_unorganized_worker": "you work in the unorganised sector",
    "is_disabled": "you are a person with a disability",
    "is_widow": "you are a widow",
    "bpl_household": "your household is on the BPL list",
    "has_girl_child": "you have a girl child",
    "is_pregnant": "you are pregnant",
    "is_shg_member": "you are a member of a women's self-help group",
    "is_street_vendor": "you are a street vendor",
    "is_artisan": "you are a traditional artisan or craftsperson",
    "wants_business_loan": "you want a loan to start or grow a small business",
    "seeks_skill_training": "you want free skill training",
    "has_bank_account": "you have a bank account",
    "no_pucca_house": "your household does not own a pucca house",
    "is_fisher": "you work in fisheries",
}

ALL_FLAGS = list(FLAG_LABELS.keys())


def load_schemes(path=DEFAULT_SCHEMES_FILE):
    """Load the scheme dataset from a JSON file."""
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def normalize_profile(raw):
    """Fill in defaults and derived values for a profile dict.

    Derived values:
      - is_woman: from gender == "female" (when the flag is not given)
      - is_farmer: from occupation == "farmer"
      - is_street_vendor / is_artisan / is_fisher: from occupation
      - is_unorganized_worker: from occupation == "unorganized_worker"
    """
    profile = dict(raw or {})

    profile["age"] = profile.get("age")
    profile["gender"] = (profile.get("gender") or "").strip().lower() or None
    profile["occupation"] = (profile.get("occupation") or "").strip().lower() or None
    profile["annual_income"] = profile.get("annual_income")
    profile["state"] = (profile.get("state") or "").strip() or None
    profile["category"] = (profile.get("category") or "").strip().upper() or None
    profile["girl_child_age"] = profile.get("girl_child_age")

    for flag in ALL_FLAGS:
        profile[flag] = bool(profile.get(flag, False))

    # Derived flags (only set them from other answers, never unset a yes).
    if profile["gender"] == "female":
        profile["is_woman"] = True
    else:
        profile["is_woman"] = bool(profile.get("is_woman", False))
    if profile["occupation"] == "farmer":
        profile["is_farmer"] = True
    if profile["occupation"] == "street_vendor":
        profile["is_street_vendor"] = True
    if profile["occupation"] == "artisan":
        profile["is_artisan"] = True
    if profile["occupation"] == "fisher":
        profile["is_fisher"] = True
    if profile["occupation"] == "unorganized_worker":
        profile["is_unorganized_worker"] = True
    if profile["occupation"] == "student":
        profile["is_student"] = True

    if profile["age"] is not None:
        profile["is_senior"] = profile["age"] >= 60
    else:
        profile["is_senior"] = bool(profile.get("is_senior", False))

    return profile


def _check_scheme(profile, scheme):
    """Return (matched: bool, reasons: list[str]) for one scheme.

    A scheme matches only when every rule in its data is satisfied.
    Each satisfied rule that actually narrowed the field adds a reason.
    """
    rules = scheme.get("rules", {})
    reasons = []

    age = profile["age"]
    if rules.get("min_age") is not None:
        if age is None or age < rules["min_age"]:
            return False, []
        reasons.append("your age (%d) is at least %d" % (age, rules["min_age"]))
    if rules.get("max_age") is not None:
        if age is None or age > rules["max_age"]:
            return False, []
        reasons.append("your age (%d) is within the limit of %d" % (age, rules["max_age"]))

    if rules.get("genders"):
        if profile["gender"] not in rules["genders"]:
            return False, []
        reasons.append("this scheme is for women" if rules["genders"] == ["female"]
                       else "your gender fits this scheme")

    if rules.get("occupations"):
        if profile["occupation"] not in rules["occupations"]:
            return False, []
        reasons.append("your occupation (%s) is covered" % profile["occupation"].replace("_", " "))

    if rules.get("categories"):
        if profile["category"] not in [c.upper() for c in rules["categories"]]:
            return False, []
        reasons.append("your category (%s) is covered" % profile["category"])

    if rules.get("max_annual_income") is not None:
        income = profile["annual_income"]
        if income is None or income > rules["max_annual_income"]:
            return False, []
        reasons.append("your annual income (Rs %s) is within the limit of Rs %s"
                       % (format(income, ","), format(rules["max_annual_income"], ",")))

    for flag in rules.get("required_flags") or []:
        if not profile.get(flag):
            return False, []
        reasons.append(FLAG_LABELS.get(flag, flag.replace("_", " ")))

    if rules.get("states"):
        if not profile["state"]:
            return False, []
        if profile["state"].lower() not in [s.lower() for s in rules["states"]]:
            return False, []
        reasons.append("you live in %s, which this scheme covers" % profile["state"])

    if rules.get("max_girl_child_age") is not None:
        girl_age = profile["girl_child_age"]
        if girl_age is None or girl_age > rules["max_girl_child_age"]:
            return False, []
        reasons.append("your girl child is %d, within the age limit of %d to open the account"
                       % (girl_age, rules["max_girl_child_age"]))

    if rules.get("sc_st_or_woman"):
        if not (profile["category"] in ("SC", "ST") or profile.get("is_woman")):
            return False, []
        if profile["category"] in ("SC", "ST"):
            reasons.append("your category (%s) is covered" % profile["category"])
        else:
            reasons.append("this scheme covers women entrepreneurs")

    if not reasons:
        reasons.append("this scheme is open to everyone and has no conditions your answers could fail")

    return True, reasons


def find_matches(profile, schemes=None):
    """Evaluate a profile against the dataset.

    Returns a list of match dicts, in dataset order. Each match carries the
    scheme's public fields plus:
      - why_matched: list of plain-word reasons
      - to_verify: list of things to confirm on the official portal
    """
    if schemes is None:
        schemes = load_schemes()
    profile = normalize_profile(profile)

    matches = []
    for scheme in schemes:
        matched, reasons = _check_scheme(profile, scheme)
        if not matched:
            continue
        matches.append({
            "id": scheme["id"],
            "name": scheme["name"],
            "level": scheme["level"],
            "tags": scheme.get("tags", []),
            "benefit": scheme["benefit"],
            "how_to_apply": scheme["how_to_apply"],
            "portal": scheme["portal"],
            "why_matched": reasons,
            "to_verify": list(scheme.get("verify", [])),
        })
    return matches


GENERAL_NOTE = (
    "These are schemes to check, based only on the answers given. "
    "Final eligibility is decided by the government on the official portal, "
    "after document verification."
)
