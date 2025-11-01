# -*- coding: utf-8 -*-
from flask import Flask, request, jsonify
import os, json, openai
from pydantic import BaseModel
from typing import Optional, Dict, Any

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY

app = Flask(__name__)

class WebhookPayload(BaseModel):
    text: str
    user_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

def load_rules():
    try:
        with open("rules.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"rules": []}

def find_matching_rule(text: str, rules: Dict[str, Any]):
    t = text.lower()
    for rule in rules.get("rules", []):
        for kw in rule.get("match_any", []):
            if kw.strip().lower() in t:
                return rule
    return None

def generate_ai_reply(user_text: str, rule=None):
    if not OPENAI_API_KEY:
        return "⚠️ لم يتم إعداد مفتاح OpenAI."
    system_prompt = "أنت مساعد ذكي يجيب بالعربية باختصار وود."
    if rule and rule.get("ai_instructions"):
        system_prompt += " " + rule["ai_instructions"]
    try:
        resp = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text}
            ],
            max_tokens=200,
            temperature=0.3
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"حدث خطأ أثناء الاتصال بالذكاء الاصطناعي: {e}"

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()
    if not data or "text" not in data:
        return jsonify({"ok": False, "error": "Invalid payload"}), 400

    text = data["text"]
    rules = load_rules()
    rule = find_matching_rule(text, rules)

    if rule:
        reply_type = rule.get("reply_type", "static")
        static_reply = rule.get("static_reply", "")
        if reply_type == "static":
            reply = static_reply
        elif reply_type == "ai":
            reply = generate_ai_reply(text, rule)
        elif reply_type == "both":
            reply = f"{static_reply}\n\n{generate_ai_reply(text, rule)}"
        else:
            reply = "⚙️ نوع الرد غير معروف."
    else:
        reply = generate_ai_reply(text)

    return jsonify({"ok": True, "reply": reply})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
