"""Tests for the Government Scheme Finder matching engine.

Run from the project root:
    python -m unittest discover -s tests -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import matcher


def names(matches):
    return {m["name"] for m in matches}


FARMER = {
    "age": 45, "gender": "male", "occupation": "farmer",
    "annual_income": 150000, "state": "Maharashtra", "category": "OBC",
    "is_farmer": True, "land_owning_farmer": True, "has_bank_account": True,
}


class TestDataset(unittest.TestCase):
    def test_dataset_is_real_and_complete(self):
        schemes = matcher.load_schemes()
        self.assertGreaterEqual(len(schemes), 25)
        for scheme in schemes:
            for field in ("id", "name", "level", "tags", "rules",
                          "benefit", "how_to_apply", "portal"):
                self.assertIn(field, scheme, scheme.get("name"))
            self.assertTrue(scheme["benefit"].strip())
            self.assertTrue(scheme["portal"].strip())


class TestFarmer(unittest.TestCase):
    def test_farmer_matches(self):
        result = names(matcher.find_matches(FARMER))
        self.assertIn("PM-KISAN Samman Nidhi", result)
        self.assertIn("Pradhan Mantri Fasal Bima Yojana (PMFBY)", result)
        self.assertIn("Kisan Credit Card (KCC)", result)

    def test_farmer_does_not_match_student_scholarships(self):
        result = names(matcher.find_matches(FARMER))
        self.assertNotIn("Post Matric Scholarship for SC Students", result)
        self.assertNotIn(
            "Central Sector Scholarship for College and University Students", result)

    def test_farmer_match_explains_why(self):
        for match in matcher.find_matches(FARMER):
            self.assertTrue(match["why_matched"], match["name"])
            self.assertTrue(match["benefit"].strip())
            self.assertTrue(match["portal"].strip())


class TestGirlChildParent(unittest.TestCase):
    def test_sukanya_matches(self):
        profile = {
            "age": 32, "gender": "female", "occupation": "salaried",
            "annual_income": 400000, "state": "Karnataka", "category": "General",
            "has_girl_child": True, "girl_child_age": 5,
        }
        result = names(matcher.find_matches(profile))
        self.assertIn("Sukanya Samriddhi Yojana", result)

    def test_sukanya_blocked_after_age_10(self):
        profile = {
            "age": 38, "gender": "female", "occupation": "salaried",
            "annual_income": 400000, "state": "Karnataka", "category": "General",
            "has_girl_child": True, "girl_child_age": 12,
        }
        result = names(matcher.find_matches(profile))
        self.assertNotIn("Sukanya Samriddhi Yojana", result)


class TestSenior(unittest.TestCase):
    def test_senior_matches_old_age_pension(self):
        profile = {
            "age": 67, "gender": "female", "occupation": "homemaker",
            "annual_income": 60000, "state": "Uttar Pradesh", "category": "General",
            "bpl_household": True, "has_bank_account": True,
        }
        result = names(matcher.find_matches(profile))
        self.assertIn("Indira Gandhi National Old Age Pension (IGNOAPS)", result)

    def test_senior_below_60_does_not_match(self):
        profile = {
            "age": 55, "gender": "male", "occupation": "unorganized_worker",
            "annual_income": 60000, "state": "Uttar Pradesh", "category": "General",
            "bpl_household": True,
        }
        result = names(matcher.find_matches(profile))
        self.assertNotIn("Indira Gandhi National Old Age Pension (IGNOAPS)", result)


class TestIncomeCaps(unittest.TestCase):
    def test_high_income_excludes_capped_schemes(self):
        profile = {
            "age": 21, "gender": "male", "occupation": "student",
            "annual_income": 5000000, "state": "Delhi", "category": "SC",
            "is_student": True, "has_bank_account": True,
        }
        result = names(matcher.find_matches(profile))
        # Income-capped schemes must be excluded.
        self.assertNotIn("Ayushman Bharat PM-JAY", result)
        self.assertNotIn("Post Matric Scholarship for SC Students", result)
        self.assertNotIn(
            "Central Sector Scholarship for College and University Students", result)
        self.assertNotIn("PM Awas Yojana Urban (PMAY-U)", result)
        # An uncapped scheme still matches the same person.
        self.assertIn("PM Jan Dhan Yojana (PMJDY)", result)

    def test_low_income_student_matches_scholarship(self):
        profile = {
            "age": 19, "gender": "female", "occupation": "student",
            "annual_income": 180000, "state": "Bihar", "category": "SC",
            "is_student": True,
        }
        result = names(matcher.find_matches(profile))
        self.assertIn("Post Matric Scholarship for SC Students", result)
        self.assertIn(
            "Central Sector Scholarship for College and University Students", result)


class TestStateAndCategoryRules(unittest.TestCase):
    def test_state_scheme_only_for_its_state(self):
        ap_farmer = dict(FARMER, state="Andhra Pradesh")
        self.assertIn("YSR Rythu Bharosa - PM KISAN (Andhra Pradesh)",
                      names(matcher.find_matches(ap_farmer)))
        self.assertNotIn("YSR Rythu Bharosa - PM KISAN (Andhra Pradesh)",
                         names(matcher.find_matches(FARMER)))

    def test_street_vendor_matches_svanidhi(self):
        profile = {
            "age": 35, "gender": "male", "occupation": "street_vendor",
            "annual_income": 120000, "state": "Gujarat", "category": "OBC",
            "is_street_vendor": True,
        }
        self.assertIn("PM SVANidhi (Street Vendor Loans)",
                      names(matcher.find_matches(profile)))

    def test_woman_shg_member_matches_lakhpati_didi(self):
        profile = {
            "age": 34, "gender": "female", "occupation": "homemaker",
            "annual_income": 80000, "state": "Odisha", "category": "ST",
            "is_shg_member": True,
        }
        self.assertIn("Lakhpati Didi Initiative",
                      names(matcher.find_matches(profile)))


if __name__ == "__main__":
    unittest.main()
