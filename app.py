import os
import json
import requests
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify

load_dotenv()


app = Flask(__name__)

WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

print("WEATHER_API_KEY:", WEATHER_API_KEY)


def get_weather_forecast(city: str):
    if not WEATHER_API_KEY:
        return {"error": "Missing WEATHER_API_KEY in .env"}

    url = "https://api.openweathermap.org/data/2.5/forecast"
    params = {"q": city, "appid": WEATHER_API_KEY, "units": "metric"}
    r = requests.get(url, params=params, timeout=20)

    if r.status_code != 200:
        return {"error": "Weather API failed", "details": r.text}

    data = r.json()
    slots = data.get("list", [])[:8]  # ~24 hours
    forecast = []
    rain_slots, windy_slots = 0, 0

    for s in slots:
        dt_txt = s.get("dt_txt")
        temp = s.get("main", {}).get("temp")
        desc = s.get("weather", [{}])[0].get("description", "")
        wind = s.get("wind", {}).get("speed", 0)

        if any(x in desc.lower() for x in ["rain", "storm", "thunder"]):
            rain_slots += 1
        if wind and wind >= 10:
            windy_slots += 1

        forecast.append({"time": dt_txt, "temp_c": temp, "desc": desc, "wind_mps": wind})

    alerts = []
    if rain_slots >= 2:
        alerts.append("High chance of rain/storm in the next 24 hours. Keep plans flexible.")
    if windy_slots >= 2:
        alerts.append("Wind may be strong. Sea travel could be rough—check boat schedules.")

    return {"city": data.get("city", {}).get("name", city), "forecast_24h": forecast, "alerts": alerts}

def call_llm(prompt: str):
    if not OPENAI_API_KEY:
        return {"error": "Missing OPENAI_API_KEY in .env"}

    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": "You are a helpful travel planning assistant."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
    }

    r = requests.post(url, headers=headers, json=payload, timeout=30)
    if r.status_code != 200:
        return {"error": "LLM API failed", "details": r.text}

    return r.json()["choices"][0]["message"]["content"]

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/itinerary", methods=["POST"])
def itinerary():
    data = request.get_json(force=True)
    destination = data.get("destination", "").strip()
    start_date = data.get("start_date", "").strip()
    end_date = data.get("end_date", "").strip()
    budget = data.get("budget", "budget").strip()
    people = data.get("people", 3)

    if not destination:
        return jsonify({"error": "Destination is required"}), 400

    prompt = f"""
Create a travel itinerary as STRICT JSON (no markdown).
Destination: {destination}
Dates: {start_date} to {end_date}
People: {people}
Budget level: {budget} (budget/mid/luxury)

Return JSON with this shape:
{{
  "summary": "...",
  "days": [
    {{
      "day": 1,
      "title": "...",
      "activities": ["...","..."],
      "transport": ["..."],
      "meals": ["Breakfast: ...", "Lunch: ...", "Dinner: ..."],
      "stay_options": {{
        "budget": ["name - approx price per night"],
        "mid": ["..."],
        "luxury": ["..."]
      }}
    }}
  ],
  "estimated_cost_bdt": {{
    "transport": 0,
    "food": 0,
    "stay": 0,
    "activities": 0,
    "misc": 0,
    "total": 0
  }},
  "tips": ["...","..."]
}}

Important:
- Keep prices realistic for Bangladesh travelers (BDT).
- Use rough estimates. No booking links needed.
"""

    ai_text = call_llm(prompt)
    if isinstance(ai_text, dict) and ai_text.get("error"):
        return jsonify(ai_text), 500

    try:
        itinerary_json = json.loads(ai_text)
        return jsonify(itinerary_json)
    except Exception:
        return jsonify({"raw": ai_text, "warning": "AI did not return valid JSON. Showing raw output."})

@app.route("/api/weather", methods=["POST"])
def weather():
    data = request.get_json(force=True)
    destination = data.get("destination", "").strip()
    if not destination:
        return jsonify({"error": "Destination is required"}), 400
    return jsonify(get_weather_forecast(destination))

@app.route("/api/blog", methods=["POST"])
def blog():
    data = request.get_json(force=True)
    destination = data.get("destination", "").strip()
    itinerary = data.get("itinerary", {})

    prompt = f"""
Write a short, friendly travel blog (300-500 words) about a trip to {destination}.
Use these itinerary details (JSON):
{json.dumps(itinerary, ensure_ascii=False)}

Style:
- 1st person plural ("we")
- Mention highlights, food, and a funny moment
- End with a memorable concluding line
"""

    blog_text = call_llm(prompt)
    if isinstance(blog_text, dict) and blog_text.get("error"):
        return jsonify(blog_text), 500

    return jsonify({"blog": blog_text})

if __name__ == "__main__":
    app.run(debug=True)
