import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from dotenv import load_dotenv
import anthropic

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-in-prod")

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
APP_PASSWORD = os.environ.get("APP_PASSWORD", "")

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

# ── Auth ────────────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if APP_PASSWORD and not session.get("authenticated"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


@app.route("/login", methods=["GET", "POST"])
def login():
    if not APP_PASSWORD:
        return redirect(url_for("index"))
    error = None
    if request.method == "POST":
        if request.form.get("password") == APP_PASSWORD:
            session["authenticated"] = True
            return redirect(url_for("index"))
        error = "Incorrect password. Try again."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# ── Pages ───────────────────────────────────────────────────────────────────

@app.route("/")
@login_required
def index():
    return render_template("landing.html")


@app.route("/build")
@login_required
def build():
    return render_template("form.html")


@app.route("/result")
@login_required
def result():
    return render_template("output.html")


# ── Generation ──────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You write polished 60-second introductions for Eliances business networking roundtables.
Eliances uses the 3G methodology: Got (what you bring), Give (what you offer the community), Get (what you're looking for).
Write in first person, conversational and confident, no bullet points, no headers — just flowing prose.
Target length: 160–170 words. Structure: Got → Give → Get, blended naturally.
Sound human and warm, not corporate. End with a clear, specific ask."""

EXAMPLE = """Here's an example of a strong 3G:

"I'm Sarah Chen, and I help e-commerce brands cut their customer acquisition costs in half using AI-driven ad targeting. Over the past eight years I've managed over $40 million in ad spend for brands ranging from early-stage DTC startups to household names you'd recognize. My clients typically see a 40% drop in cost-per-acquisition within the first 90 days.

For Eliances members, I'm offering a free 30-minute ad audit — I'll look at your current campaigns and give you three specific things you can change this week to improve performance. No pitch, just value.

What I'm looking for is an introduction to any e-commerce founders doing at least $500K a year in revenue who feel like they're leaving money on the table with their ads. If that sounds like someone you know, I'd love a warm intro."
"""

def build_user_prompt(data: dict) -> str:
    return f"""Please write a 3G presentation for this Eliances member based on their answers below.

--- GOT ---
Name and role: {data.get("got_name_role", "")}
Who they help: {data.get("got_who", "")}
Result they get clients: {data.get("got_result", "")}
Credibility / experience: {data.get("got_cred", "") or "Not provided"}

--- GIVE ---
What they offer Eliances members: {data.get("give_offer", "")}
Who this offer is best for: {data.get("give_who", "")}

--- GET ---
Exactly who they're looking for: {data.get("get_who", "")}
Best way to connect: {data.get("get_how", "")}

{EXAMPLE}

Write the 3G now. Remember: 160–170 words, first person, conversational, no bullet points."""


@app.route("/generate", methods=["POST"])
@login_required
def generate():
    data = request.get_json(silent=True) or {}

    required = ["got_name_role", "got_who", "got_result", "give_offer", "give_who", "get_who", "get_how"]
    for field in required:
        if not data.get(field, "").strip():
            return jsonify({"error": f"Missing required field: {field}"}), 400

    try:
        message = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=400,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": build_user_prompt(data)}],
        )
        result = message.content[0].text.strip()
        return jsonify({"result": result})
    except anthropic.AuthenticationError:
        return jsonify({"error": "Invalid API key. Check your .env file."}), 500
    except anthropic.APIError as e:
        return jsonify({"error": f"API error: {str(e)}"}), 500


if __name__ == "__main__":
    if not ANTHROPIC_API_KEY:
        print("WARNING: ANTHROPIC_API_KEY not set. Add it to your .env file.")
    app.run(debug=True, port=5000)
