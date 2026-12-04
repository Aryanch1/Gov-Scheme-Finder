#!/usr/bin/env python3
"""Government Scheme Finder - web API.

Run:
    pip install flask
    python app.py
    (serves on http://127.0.0.1:5000)

Endpoints:
    GET  /health   -> {"status": "ok", "schemes": <count>}
    GET  /schemes  -> the full curated dataset
    POST /match    -> body: a profile JSON; returns the matching schemes,
                      each with why it matched and what to verify.

Example:
    curl -X POST http://127.0.0.1:5000/match \
         -H "Content-Type: application/json" \
         -d @examples/farmer.json
"""

from flask import Flask, jsonify, request

import matcher

app = Flask(__name__)
SCHEMES = matcher.load_schemes()


@app.get("/health")
def health():
    return jsonify({"status": "ok", "schemes": len(SCHEMES)})


@app.get("/schemes")
def schemes():
    return jsonify({"count": len(SCHEMES), "schemes": SCHEMES})


@app.post("/match")
def match():
    profile = request.get_json(silent=True)
    if profile is None:
        return jsonify({"error": "Send a profile as a JSON body."}), 400
    matches = matcher.find_matches(profile, SCHEMES)
    return jsonify({
        "profile": matcher.normalize_profile(profile),
        "count": len(matches),
        "matches": matches,
        "note": matcher.GENERAL_NOTE,
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
