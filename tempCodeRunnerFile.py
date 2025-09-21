from chatterbot import ChatBot
from chatterbot.logic import LogicAdapter
from chatterbot.conversation import Statement
from flask import Flask, render_template, request, jsonify
import json
import re
import random

# ------------------ Custom Medical Adapter ------------------ #
class MedicalAdapter(LogicAdapter):
    def __init__(self, chatbot, **kwargs):
        super().__init__(chatbot, **kwargs)
        with open("medical_data.json", "r") as f:
            self.rules = json.load(f)

        self.positive_replies = ["✅ Got it!", "👍 Okay!", "🙂 Noted!", "👌 Let's check that."]
        self.doctor_disclaimer = "⚠️ Please consult a doctor for a proper diagnosis if symptoms persist or worsen."

    def can_process(self, statement):
        return True

    def extract_duration(self, text):
        """Detect duration from user input like '4 days', 'for 1 week'"""
        days_match = re.search(r'(\d+)\s*day', text)
        weeks_match = re.search(r'(\d+)\s*week', text)
        if days_match:
            return int(days_match.group(1))
        elif weeks_match:
            return int(weeks_match.group(1)) * 7
        return 0

    def process(self, statement, additional_response_selection_parameters=None):
        text = statement.text.lower()
        duration = self.extract_duration(text)

        matched_condition = None
        for condition_name, info in self.rules.items():
            if info.get("symptom", "").lower() in text:
                matched_condition = info
                break

        if matched_condition:
            # If the condition has quick replies and no duration provided yet
            if matched_condition.get("quickReplies") and duration == 0:
                return Statement(json.dumps({
                    "reply": f"🧐 How long have you been experiencing {matched_condition['symptom']}?",
                    "quickReplies": matched_condition["quickReplies"]
                }), confidence=1.0)

            # Generate final response
            response_text = random.choice(self.positive_replies) + "\n\n"
            response_text += f"🩺 Condition: **{matched_condition['possible_condition']}**\n"
            response_text += f"💊 Recommended Medicine: {matched_condition['medicine']}\n"
            response_text += f"🛡️ Advice: {matched_condition['advice']}\n"
            response_text += f"📋 Precautions: {matched_condition['precautions']}\n\n"
            response_text += self.doctor_disclaimer

            return Statement(json.dumps({
                "reply": response_text,
                "quickReplies": []
            }), confidence=1.0)

        # Fallback if no condition matched
        return Statement(json.dumps({
            "reply": "🤔 I’m not sure about that. Could you describe your symptom in more detail?",
            "quickReplies": []
        }), confidence=0.8)


# ------------------ Flask App ------------------ #
app = Flask(__name__)

bot = ChatBot(
    "MedicalBot",
    read_only=True,
    logic_adapters=[{"import_path": "__main__.MedicalAdapter"}]
)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/get")
def get_bot_response():
    user_text = request.args.get("userMessage")
    if not user_text:
        return jsonify({"reply": "⚠️ Please enter a symptom.", "quickReplies": []})

    response = bot.get_response(user_text)
    try:
        return jsonify(json.loads(str(response)))
    except json.JSONDecodeError:
        return jsonify({"reply": str(response), "quickReplies": []})

if __name__ == "__main__":
    app.run(debug=True)
