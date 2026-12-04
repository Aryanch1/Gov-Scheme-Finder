#!/usr/bin/env python3
"""Government Scheme Finder - command line tool.

Usage:
    python find.py                Answer a few questions, get matching schemes.
    python find.py profile.json   Load a saved profile and match it.
    python find.py profile.json --json   Print the matches as JSON.

This tool only suggests schemes to check. Final eligibility is always
confirmed on the official portal named for each scheme.
"""

import argparse
import json
import sys

import matcher

OCCUPATIONS = [
    "farmer", "student", "self_employed", "salaried", "unorganized_worker",
    "street_vendor", "artisan", "homemaker", "unemployed", "fisher", "other",
]
CATEGORIES = ["General", "OBC", "SC", "ST", "EWS", "Minority"]


def _ask(text):
    try:
        return input(text).strip()
    except EOFError:
        return ""


def _ask_int(text):
    while True:
        value = _ask(text)
        if value == "":
            return None
        try:
            return int(value.replace(",", "").replace("Rs", "").strip())
        except ValueError:
            print("  Please type a number, for example 150000.")


def _ask_yes_no(text):
    while True:
        value = _ask(text + " (y/n) ").lower()
        if value in ("y", "yes"):
            return True
        if value in ("n", "no", ""):
            return False
        print("  Please answer y or n.")


def _ask_choice(text, options):
    print(text)
    for i, option in enumerate(options, 1):
        print("   %d. %s" % (i, option.replace("_", " ")))
    while True:
        value = _ask("Type the number: ")
        if value.isdigit() and 1 <= int(value) <= len(options):
            return options[int(value) - 1]
        print("  Please type a number between 1 and %d." % len(options))


def interactive_profile():
    print("=" * 64)
    print("GOVERNMENT SCHEME FINDER")
    print("Answer a few questions and see the Indian government schemes")
    print("you may qualify for. This takes about two minutes.")
    print("=" * 64)

    age = _ask_int("1. What is your age? ")
    gender = _ask_choice("2. Your gender:", ["female", "male", "other"])
    occupation = _ask_choice("3. What best describes your work?", OCCUPATIONS)
    income = _ask_int("4. Your total household income for one full year, in rupees\n"
                      "   (for example 150000). Leave blank if you do not know: ")
    state = _ask("5. Which state do you live in? (for example Maharashtra) ")
    category = _ask_choice("6. Your category:", CATEGORIES)

    profile = {
        "age": age,
        "gender": gender,
        "occupation": occupation,
        "annual_income": income,
        "state": state or None,
        "category": category,
    }

    print("Now some yes or no questions. Answer for yourself and your household.")
    profile["is_student"] = _ask_yes_no("7. Are you a student right now?")
    profile["is_farmer"] = _ask_yes_no("8. Do you do farming?")
    profile["land_owning_farmer"] = _ask_yes_no(
        "9. Is agricultural land recorded in your own name?")
    profile["bpl_household"] = _ask_yes_no(
        "10. Is your household on the BPL list (BPL or Antyodaya ration card)?")
    profile["has_bank_account"] = _ask_yes_no("11. Do you have a bank account?")
    profile["is_disabled"] = _ask_yes_no(
        "12. Are you a person with a disability (with a certificate)?")
    if gender == "female":
        profile["is_widow"] = _ask_yes_no("13. Are you a widow?")
        profile["is_pregnant"] = _ask_yes_no(
            "14. Are you pregnant, expecting your first child?")
        profile["is_shg_member"] = _ask_yes_no(
            "15. Are you a member of a women's self-help group (SHG)?")
    profile["has_girl_child"] = _ask_yes_no("16. Do you have a girl child?")
    if profile["has_girl_child"]:
        profile["girl_child_age"] = _ask_int("    What is her age? ")
    profile["is_street_vendor"] = _ask_yes_no("17. Do you sell goods on the street or from a cart?")
    profile["is_artisan"] = _ask_yes_no(
        "18. Are you a traditional artisan or craftsperson (carpenter, potter, tailor, etc.)?")
    profile["is_unorganized_worker"] = _ask_yes_no(
        "19. Do you work in the unorganised sector (daily wage, domestic work, construction, etc.)?")
    profile["wants_business_loan"] = _ask_yes_no(
        "20. Do you want a loan to start or grow a small business?")
    profile["seeks_skill_training"] = _ask_yes_no("21. Do you want free skill training?")
    profile["no_pucca_house"] = _ask_yes_no(
        "22. Is it true that your household does not own a pucca house?")
    profile["is_fisher"] = _ask_yes_no("23. Do you work in fishing or fish farming?")
    return profile


def print_results(profile, matches):
    print()
    print("=" * 64)
    if not matches:
        print("No schemes in the current list matched your answers.")
        print("That can change when new schemes are added to the list, and")
        print("your state may run schemes that are not in this list yet.")
    else:
        print("You may qualify for %d scheme(s). Check each one below." % len(matches))
    print("=" * 64)
    for i, match in enumerate(matches, 1):
        print()
        print("%d. %s  [%s government]" % (i, match["name"], match["level"]))
        print("   Benefit: %s" % match["benefit"])
        print("   Why it matched you:")
        for reason in match["why_matched"]:
            print("     - %s" % reason)
        if match["to_verify"]:
            print("   Still to verify on the official portal:")
            for item in match["to_verify"]:
                print("     - %s" % item)
        print("   How to apply: %s" % match["how_to_apply"])
        print("   Official portal: %s" % match["portal"])
    print()
    print("-" * 64)
    print("IMPORTANT: %s" % matcher.GENERAL_NOTE)
    print("-" * 64)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Find Indian government schemes you may qualify for.")
    parser.add_argument("profile", nargs="?", help="Path to a profile JSON file. Omit to answer questions.")
    parser.add_argument("--json", action="store_true", help="Print matches as JSON instead of text.")
    args = parser.parse_args(argv)

    if args.profile:
        with open(args.profile, "r", encoding="utf-8") as fh:
            profile = json.load(fh)
    else:
        profile = interactive_profile()

    matches = matcher.find_matches(profile)

    if args.json:
        print(json.dumps({"profile": matcher.normalize_profile(profile),
                          "count": len(matches),
                          "matches": matches,
                          "note": matcher.GENERAL_NOTE}, indent=2, ensure_ascii=False))
    else:
        print_results(profile, matches)
    return 0


if __name__ == "__main__":
    sys.exit(main())
