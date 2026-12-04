# Government Scheme Finder

Answer a few simple questions about yourself, and this tool finds the Indian
government schemes you may qualify for, from a curated list of **35 real
schemes** that ships with the project.

For every scheme it finds, it tells you, in plain words:

- **What the benefit is** (for example, "Rs 6,000 per year paid directly to
  the farmer's bank account")
- **Why it matched you** (which of your answers qualified you)
- **What still has to be verified** on the official portal
- **How to apply**, and the **official portal** name

It runs fully offline. No account, no internet, no data leaves your computer.

## Who it helps

Most government schemes fail to reach people for one simple reason: people do
not know the schemes exist, or cannot tell whether they qualify. This tool is
for them, and for the people who help them:

- A farmer who has heard of PM-KISAN but not of crop insurance or the soil
  health card
- A mother who qualifies for a maternity benefit and a savings account for her
  daughter, and does not know either exists
- A senior citizen in a BPL household who has never claimed a pension
- Community workers, CSC operators, teachers and family members who sit with
  someone and check on their behalf

## Important: schemes to check, not a promise

This tool shows **schemes to check**, based only on the answers given. Final
eligibility is decided by the government on the official portal, after
document verification. Always confirm on the official portal named in the
result before relying on a benefit. Scheme amounts and rules also change over
time; the portal is the final word.

## Install

You need Python 3.9 or newer. The command line tool uses only the Python
standard library, so there is nothing to install for it:

```bash
git clone <this-repo-url>
cd gov-scheme-finder
python find.py
```

For the web API you also need Flask:

```bash
pip install -r requirements.txt
python app.py
```

## How to use

### 1. Answer the questions (interactive)

```bash
python find.py
```

It asks about your age, gender, work, yearly household income, state,
category, and a short list of yes or no questions (student, farmer, land in
your name, BPL household, bank account, girl child, and so on). It then prints
your matching schemes.

### 2. Use a saved profile file

A profile is a small JSON file. Three ready examples are in `examples/`:

```bash
python find.py examples/farmer.json
python find.py examples/senior.json
python find.py examples/mother.json
```

`examples/farmer.json` is a 45 year old farmer from Maharashtra with land in
his name and a household income of Rs 1,50,000 a year:

```json
{
  "age": 45, "gender": "male", "occupation": "farmer",
  "annual_income": 150000, "state": "Maharashtra", "category": "OBC",
  "is_farmer": true, "land_owning_farmer": true, "has_bank_account": true
}
```

Real output of that run (first three of the eleven matches shown):

```
================================================================
You may qualify for 11 scheme(s). Check each one below.
================================================================

1. PM-KISAN Samman Nidhi  [central government]
   Benefit: Rs 6,000 per year paid directly to the farmer's bank account in three instalments of Rs 2,000.
   Why it matched you:
     - you own agricultural land in your name
   Still to verify on the official portal:
     - Land must be recorded in your name in state land records
     - Income tax payers, serving/retired government employees (except Group D/MTS) and professionals such as doctors and engineers are excluded
   How to apply: Register on the PM-KISAN portal or at a Common Service Centre (CSC) with Aadhaar, land records and bank details. eKYC is compulsory.
   Official portal: pmkisan.gov.in

2. Pradhan Mantri Fasal Bima Yojana (PMFBY)  [central government]
   Benefit: Crop insurance against loss from drought, flood, hail, pests and disease. The farmer pays only 1.5 to 2 percent of the premium; the government pays the rest.
   Why it matched you:
     - you are a farmer
   Still to verify on the official portal:
     - Your crop and district must be notified for the season
     - Enrolment closes on a fixed cut-off date each season
   How to apply: Enrol on the PMFBY portal, through your bank, or at a CSC before the season's cut-off date for your crop.
   Official portal: pmfby.gov.in

3. Kisan Credit Card (KCC)  [central government]
   Benefit: A bank credit card for crop and farm expenses with a limit up to Rs 3 lakh at an effective interest rate of about 4 percent on timely repayment.
   Why it matched you:
     - your age (45) is at least 18
     - you are a farmer
   ...
```

The same person also matched PM Krishi Sinchayee, Soil Health Card, Atal
Bhujal (Maharashtra is a covered state), Ayushman Bharat PM-JAY, Janaushadhi,
Jan Dhan, PM Jeevan Jyoti Bima and PM Suraksha Bima: 11 schemes in total. He
did **not** match the student scholarships, because he is not a student.

The other examples, real results:

- `examples/senior.json` (67 year old widow, BPL household, Uttar Pradesh):
  **8 schemes**, including the Indira Gandhi National Old Age Pension, the
  Widow Pension, PM-JAY health cover and Ujjwala.
- `examples/mother.json` (29 year old pregnant mother in Bihar with a
  4 year old daughter, BPL household): **13 schemes**, including Sukanya
  Samriddhi for her daughter, PM Matru Vandana for the pregnancy, and
  PM Awas Yojana Gramin.

### 3. Get the result as JSON

```bash
python find.py examples/farmer.json --json
```

### 4. Use the web API

```bash
python app.py
curl -X POST http://127.0.0.1:5000/match \
     -H "Content-Type: application/json" \
     -d @examples/farmer.json
```

The API returns the same matches as JSON (`count: 11` for the farmer profile),
each with `why_matched` and `to_verify`. `GET /health` reports the number of
schemes loaded, and `GET /schemes` returns the full dataset.

## How it works (the process, step by step)

1. **The dataset** (`schemes.json`) holds every scheme as data: its name,
   whether it is a central or state scheme, the benefit in plain words, how
   to apply, the official portal, and its **eligibility rules as data**:
   minimum and maximum age, covered occupations, covered categories, a
   maximum annual income, the states it runs in, and the yes or no facts it
   needs (for example "land recorded in your name").
2. **Your answers become a profile.** The questionnaire (or your JSON file)
   collects the same facts the rules check: age, gender, occupation, income,
   state, category, and the yes or no flags. A few answers are derived for
   you: if your occupation is "farmer", the `is_farmer` fact is set; if your
   gender is "female", the woman-specific rules can see it.
3. **The engine checks every scheme** (`matcher.py`). A scheme matches only
   when **every** rule in its data is satisfied by your profile. There is no
   guessing and no partial match.
4. **Each match explains itself.** For every rule that was satisfied, the
   engine writes the reason in plain words ("your annual income (Rs 1,50,000)
   is within the limit of Rs 2,50,000"). The scheme's own "verify" list is
   attached unchanged, so you know what the portal will still check.
5. **You confirm on the official portal.** The tool stops at a suggestion.
   The portal named in the result is where eligibility is finally decided.

## The schemes in the list

35 schemes: PM-KISAN, PM Fasal Bima, Kisan Credit Card, PM Krishi Sinchayee,
Soil Health Card, Atal Bhujal, Ayushman Bharat PM-JAY, Janaushadhi, Sukanya
Samriddhi, Beti Bachao Beti Padhao, PM Matru Vandana, PM Awas Yojana Gramin
and Urban, Post Matric Scholarship (SC), Central Sector Scholarship, PM
Kaushal Vikas, Atal Pension, PM Jan Dhan, PM Jeevan Jyoti Bima, PM Suraksha
Bima, PM Shram Yogi Maan-dhan, e-Shram, the Indira Gandhi old age, widow and
disability pensions, Stand-Up India, PM Mudra, PMEGP, PM SVANidhi, PM
Vishwakarma, Lakhpati Didi, PM Ujjwala, Saubhagya, PM Matsya Sampada, and one
state scheme (YSR Rythu Bharosa, Andhra Pradesh) that shows how state rules
work.

## How to add a scheme

Open `schemes.json` and add one object. Copy an existing scheme and change the
values:

- `rules.min_age` / `rules.max_age`: age limits, or `null` for none
- `rules.occupations`: list of occupations covered, or `null` for all
  (occupation words used in profiles: farmer, student, self_employed,
  salaried, unorganized_worker, street_vendor, artisan, homemaker,
  unemployed, fisher, other)
- `rules.categories`: list such as `["SC"]`, or `null` for all
- `rules.max_annual_income`: income ceiling in rupees per year, or `null`
- `rules.required_flags`: yes or no facts that must all be true. The flags
  are listed in `matcher.py` under `FLAG_LABELS`
- `rules.states`: list of states, or `null` for all India
- `rules.max_girl_child_age`: for girl child account schemes, or `null`
- `rules.sc_st_or_woman`: `true` for Stand-Up India style rules
- `benefit`, `how_to_apply`, `portal`, and a `verify` list of what the
  portal will still check

Then run the tests to make sure the file is still valid:

```bash
python -m unittest discover -s tests -v
```

## Tests

13 tests cover the dataset itself and the matching behaviour: a farmer
matches PM-KISAN and Fasal Bima but not the student scholarships; a parent of
a young girl matches Sukanya Samriddhi and stops matching after the girl
turns 10; a senior in a BPL household matches the old age pension; a high
income profile is excluded from every income-capped scheme; a state scheme
matches only in its own state.

```
Ran 13 tests in 0.010s

OK
```

## Project structure

```
gov-scheme-finder/
├── find.py            Command line tool (interactive + profile file modes)
├── app.py             Flask web API (POST /match, GET /health, GET /schemes)
├── matcher.py         The rule engine: profile in, explained matches out
├── schemes.json       The curated dataset of 35 schemes and their rules
├── examples/
│   ├── farmer.json    Example profile: farmer, Maharashtra
│   ├── senior.json    Example profile: senior widow, Uttar Pradesh
│   └── mother.json    Example profile: young mother, Bihar
├── tests/
│   └── test_matcher.py
├── requirements.txt   Flask, only needed for the web API
└── LICENSE            MIT
```

## License

MIT. Copyright (c) 2026 Aryanmouli Cherupalli.
