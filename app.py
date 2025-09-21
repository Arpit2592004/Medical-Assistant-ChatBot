import os
import random
from flask import Flask, render_template, request, jsonify, session
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure Gemini
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

app = Flask(__name__)
app.secret_key = "supersecretkey"

positive_replies = [ "👍 Okay!", "🙂 Noted!", "👌 Let's check that."]
doctor_disclaimer = "⚠️ Please consult a doctor for a proper diagnosis if symptoms persist or worsen."

# Predefined cross-questions for common symptoms
symptom_questions = {
    "fever": [
        "What is your current temperature (in °C)?",
        "Since when have you had the fever?",
        "Do you have chills or sweating?",
        "Have you taken any medicine for it?"
    ],
    "cough": [
        "Is it a dry cough or with mucus?",
        "How long have you had the cough?",
        "Do you have fever or breathing difficulty?",
        "Any recent cold or flu symptoms?"
    ],
    "headache": [
        "Where exactly is the pain (front, back, one side)?",
        "How severe is the pain (scale 1-10)?",
        "Do you have nausea, vomiting, or vision problems?",
        "Did you recently have lack of sleep or stress?"
    ],
    "stomach pain": [
        "Where in your stomach do you feel the pain?",
        "Is it constant or comes and goes?",
        "Do you have vomiting or diarrhea?",
        "Have you eaten anything unusual recently?"
    ]
}

@app.route("/")
def index():
    session.clear()
    return render_template("index.html")

@app.route("/get")
def get_response():
    user_text = request.args.get("userMessage")
    if not user_text:
        return jsonify({"reply": "⚠️ Please enter a symptom."})

    try:
        # If first user input → detect symptom & prepare questions
        if "symptom" not in session:
            session["symptom"] = user_text
            session["questions_asked"] = 0
            session["answers"] = []

            # Match with predefined questions
            selected_questions = None
            for key in symptom_questions:
                if key in user_text.lower():
                    selected_questions = symptom_questions[key]
                    break

            # If no predefined questions → dynamically generate with Gemini
            if not selected_questions:
                model = genai.GenerativeModel("gemini-1.5-flash")
                q_prompt = f"""
                The user reported the symptom: "{user_text}".
                Generate 4 short, relevant follow-up questions to clarify this symptom.
                Keep them conversational and easy to answer.
                Return ONLY the questions, each on a new line, no extra text.
                """
                q_response = model.generate_content(q_prompt)
                selected_questions = q_response.text.strip().split("\n")

            session["questions"] = selected_questions

            return jsonify({
                "reply": f"{random.choice(positive_replies)} Let's get some details first:\n\n{session['questions'][0]}"
            })

        # Collect answers to cross-questions
        session["answers"].append(user_text)
        session["questions_asked"] += 1

        if session["questions_asked"] < len(session["questions"]):
            return jsonify({"reply": session["questions"][session["questions_asked"]]})

        # All questions answered → generate final medical response
        model = genai.GenerativeModel("gemini-1.5-flash")
        prompt = f"""
        You are a helpful medical assistant chatbot.
        User symptom: {session['symptom']}
        Additional details provided by user:
        {session['answers']}

        Respond in a short, structured way like this:
        - Condition: (name)
        - Recommended Medicine: (OTC medicine if possible)
        - Advice: (short advice)
        - Precautions: (short points)
        """

        response = model.generate_content(prompt)
        reply_text = response.text

        session.clear()
        return jsonify({
            "reply": random.choice(positive_replies) + "\n\n" + reply_text + "\n\n" + doctor_disclaimer
        })

    except Exception as e:
        return jsonify({"reply": f"❌ Error: {str(e)}"})

if __name__ == "__main__":
    app.run(debug=True)
