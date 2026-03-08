"""
🚀 SPACE EXPLORER AGENT
Astronomy Guide Powered by Real NASA Data

SETUP:
1. pip install requests gradio
2. Replace YOUR_GROQ_KEY_HERE with your key from console.groq.com
3. Run this file — open http://127.0.0.1:7860 in browser
"""

import requests
import gradio as gr
from datetime import date

# ══════════════════════════════════════════
#  STEP 1 — PASTE YOUR KEYS HERE
# ══════════════════════════════════════════
GROQ_API_KEY = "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"   # free at console.groq.com
NASA_API_KEY  = "DEMO_KEY"            # works for testing, free at api.nasa.gov


# ══════════════════════════════════════════
#  ARCHITECTURE (printed on startup)
# ══════════════════════════════════════════
ARCHITECTURE = """
+----------------+   1. Natural Language Query    +----------------------+
|                | -----------------------------> |                      |
| User Interface |                                |  Agent Core (LLM)    |
|  (Gradio Chat) |   6. Final Formatted Response  |  - Intent Detection  |
|                | <----------------------------- |  - Tool Selection    |
+----------------+                                +----------+-----------+
                                                             |
                                              2. Call tool  |
                                                             v
+----------------------------+  3. API Call  +--------------+----------+
|                            | <------------ |                         |
|  External Services         |               |   Toolset / Functions   |
|  (NASA Open APIs)          |  4. Raw Data  |   - get_apod()          |
|  - APOD API                | ------------> |   - get_mars_photos()   |
|  - Mars Rover Photos API   |               |   - get_space_fact()    |
+----------------------------+               +-------------------------+
                                                             |
                                          5. Synthesize     |
                                                             v
                                             +-------------+----------+
                                             |                        |
                                             |   Memory (Session)     |
                                             |   - Tracks topics      |
                                             |   - Chat history       |
                                             +------------------------+
"""


# ══════════════════════════════════════════
#  STEP 4 — TOOLS
# ══════════════════════════════════════════

def get_apod(date_str="today"):
    """Tool 1: Get NASA Astronomy Picture of the Day"""
    try:
        if not date_str or date_str == "today":
            date_str = date.today().strftime("%Y-%m-%d")
        resp = requests.get(
            "https://api.nasa.gov/planetary/apod",
            params={"api_key": NASA_API_KEY, "date": date_str},
            timeout=10
        )
        resp.raise_for_status()
        d = resp.json()
        return {
            "ok": True,
            "title": d.get("title", ""),
            "date": d.get("date", date_str),
            "explanation": d.get("explanation", "")[:600],
            "url": d.get("url", ""),
            "copyright": d.get("copyright", "NASA")
        }
    except Exception as e:
        return {
            "ok": False,
            "title": "Pillars of Creation (Demo)",
            "date": date_str,
            "explanation": "Huge gas columns in the Eagle Nebula where new stars are born, 6500 light years away.",
            "url": "https://apod.nasa.gov/apod/image/2401/M16_WebbOpt_1080.jpg",
            "error": str(e)
        }


def get_mars_photos(date_str="2023-06-01", rover="curiosity"):
    """Tool 2: Get Mars Rover Photos"""
    try:
        resp = requests.get(
            f"https://api.nasa.gov/mars-photos/api/v1/rovers/{rover}/photos",
            params={"api_key": NASA_API_KEY, "earth_date": date_str, "camera": "NAVCAM"},
            timeout=10
        )
        resp.raise_for_status()
        photos = resp.json().get("photos", [])
        if not photos:
            return {"ok": True, "found": False,
                    "message": f"No photos for {rover} on {date_str}. Try 2023-06-01."}
        return {
            "ok": True, "found": True,
            "total": len(photos),
            "url": photos[0]["img_src"],
            "rover": rover.capitalize(),
            "date": date_str
        }
    except Exception as e:
        return {"ok": False, "found": False, "error": str(e)}


def get_space_fact(topic="space"):
    """Tool 3: Get a fun space fact"""
    facts = {
        "mars":       "Mars has the biggest volcano in the solar system — Olympus Mons — 3x taller than Everest!",
        "moon":       "The Moon drifts 3.8 cm away from Earth every year — the same rate your fingernails grow!",
        "sun":        "One million Earths could fit inside the Sun!",
        "black hole": "Scientists call being stretched by a black hole 'spaghettification' — you'd become a noodle!",
        "iss":        "The ISS sees 16 sunrises every single day because it orbits Earth every 90 minutes!",
        "galaxy":     "There are more galaxies in the universe than grains of sand on all Earth's beaches!",
        "jupiter":    "Jupiter's Great Red Spot is a storm that has been raging for over 350 years!",
        "saturn":     "Saturn's rings are made of ice and rock — and they are only about 10 meters thick in places!",
        "space":      "In space you can't cry properly — tears form a bubble around your eye with no gravity!"
    }
    t = topic.lower()
    for key in facts:
        if key in t:
            return facts[key]
    return facts["space"]


# ══════════════════════════════════════════
#  STEP 5 — CALL GROQ LLM
# ══════════════════════════════════════════

def ask_llm(user_message, tool_data, history):
    """Send message + tool data to Groq LLM and get response"""
    if GROQ_API_KEY == "YOUR_GROQ_KEY_HERE":
        return ("⚠️ Groq API key not set!\n\n"
                "Open this file and replace YOUR_GROQ_KEY_HERE on line 14\n"
                "with your free key from https://console.groq.com")
    try:
        system = """You are the Space Explorer Agent 🚀 — an enthusiastic NASA astronomy guide!

Rules:
- Explain everything like the user is a curious 10-year-old
- Use simple words, fun analogies, and emojis 🌌⭐
- Always format your reply as:
  🔭 **[Topic name]**
  📝 **Simply explained:** [your explanation]
  🌟 **Wow fact:** [cool fact]
  🔗 **See it:** [image URL if available]"""

        messages = [{"role": "system", "content": system}]

        # Add last 4 messages from history (memory)
        for h in history[-4:]:
            messages.append({"role": "user",      "content": h[0]})
            messages.append({"role": "assistant", "content": h[1]})

        messages.append({
            "role": "user",
            "content": f"User asked: {user_message}\n\nNASA Tool Data:\n{tool_data}\n\nGive an exciting student-friendly response!"
        })

        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "llama3-8b-8192",
                "messages": messages,
                "temperature": 0.4,
                "max_tokens": 1024
            },
            timeout=30
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    except Exception as e:
        return f"❌ LLM Error: {str(e)}\n\nCheck your Groq API key is correct."


# ══════════════════════════════════════════
#  STEP 6 — AGENT BRAIN (intent + tools)
# ══════════════════════════════════════════

explored_topics = []  # Memory — tracks what user has explored

def run_agent(user_message, history):
    """Main agent function — detects intent, calls tools, returns response"""
    if not user_message.strip():
        return history, ""

    msg = user_message.lower()
    tool_data = ""
    image_url = ""

    # Track topics in memory
    for kw in ["mars", "moon", "sun", "black hole", "galaxy", "iss", "saturn", "jupiter"]:
        if kw in msg and kw not in explored_topics:
            explored_topics.append(kw)

    # Intent detection + tool calling
    if any(w in msg for w in ["apod", "picture of the day", "astronomy picture",
                               "space picture", "today's space", "show me today",
                               "nasa image", "show apod"]):
        # Extract date if mentioned
        import re
        match = re.search(r'\d{4}-\d{2}-\d{2}', user_message)
        date_str = match.group() if match else "today"

        print(f"🛠️  Calling tool: get_apod({date_str})")
        data = get_apod(date_str)
        image_url = data.get("url", "")
        tool_data = (f"Title: {data['title']}\n"
                     f"Date: {data['date']}\n"
                     f"Description: {data['explanation']}\n"
                     f"Image URL: {image_url}\n"
                     f"Copyright: {data.get('copyright', 'NASA')}")

    elif any(w in msg for w in ["mars", "rover", "curiosity", "opportunity", "spirit"]):
        import re
        match = re.search(r'\d{4}-\d{2}-\d{2}', user_message)
        date_str = match.group() if match else "2023-06-01"
        rover = "opportunity" if "opportunity" in msg else ("spirit" if "spirit" in msg else "curiosity")

        print(f"🛠️  Calling tool: get_mars_photos({date_str}, {rover})")
        data = get_mars_photos(date_str, rover)
        if data.get("found"):
            image_url = data.get("url", "")
            tool_data = (f"Mars {data['rover']} rover photo on {data['date']}\n"
                         f"Total photos found: {data['total']}\n"
                         f"Photo URL: {image_url}")
        else:
            tool_data = data.get("message", "No Mars photos found. Try 2023-06-01.")

    else:
        # General space question — get a fact
        topic = "space"
        for kw in ["moon", "sun", "black hole", "iss", "galaxy", "jupiter", "saturn", "mars"]:
            if kw in msg:
                topic = kw
                break
        print(f"🛠️  Calling tool: get_space_fact({topic})")
        fact = get_space_fact(topic)
        tool_data = f"Space fact about {topic}: {fact}"

    # Call LLM with tool data
    print("🤖 Asking LLM...")
    response = ask_llm(user_message, tool_data, history)

    # Add image URL if not already in response
    if image_url and image_url not in response:
        response += f"\n\n🖼️ **Image link:** {image_url}"

    # Show memory summary
    if len(explored_topics) >= 2:
        response += f"\n\n📚 *Topics explored: {', '.join(explored_topics)}*"

    print(f"✅ Done!\n")
    history.append((user_message, response))
    return history, ""


# ══════════════════════════════════════════
#  STEP 7 — GRADIO UI
# ══════════════════════════════════════════

def build_ui():
    with gr.Blocks(title="Space Explorer Agent") as app:

        gr.HTML("""
        <div style="text-align:center; padding:15px; background:#0d1117; border-radius:10px; margin-bottom:10px">
            <h1 style="color:white; margin:0">🚀 Space Explorer Agent</h1>
            <p style="color:#aaa; margin:5px 0 0">Astronomy Guide Powered by Real NASA Data</p>
        </div>
        """)

        with gr.Row():
            # Left: Chat
            with gr.Column(scale=4):
                chatbot = gr.Chatbot(label="Chat", height=460)
                with gr.Row():
                    msg = gr.Textbox(
                        label="Ask anything about space...",
                        placeholder="e.g. Show me today's space picture",
                        scale=5
                    )
                    send_btn = gr.Button("🚀 Ask", variant="primary", scale=1)
                clear_btn = gr.Button("🗑️ Clear Chat", variant="secondary")

            # Right: Example prompts
            with gr.Column(scale=1):
                gr.Markdown("### 💡 Try asking:")
                for prompt in [
                    "Show me today's astronomy picture",
                    "Show APOD for 2024-07-04",
                    "Mars Curiosity photos 2023-06-01",
                    "Tell me about black holes",
                    "What is a nebula?",
                    "Fun fact about the Moon",
                    "What is the ISS?",
                    "Tell me about galaxies",
                ]:
                    gr.Button(prompt, size="sm").click(
                        fn=lambda p=prompt: p, outputs=msg
                    )

        # Architecture diagram (collapsible)
        with gr.Accordion("🏗️ System Architecture — click to expand", open=False):
            gr.Textbox(value=ARCHITECTURE, lines=18, interactive=False, label="Data Flow")

        # Wire buttons
        send_btn.click(run_agent, inputs=[msg, chatbot], outputs=[chatbot, msg])
        msg.submit(run_agent,     inputs=[msg, chatbot], outputs=[chatbot, msg])
        clear_btn.click(fn=lambda: ([], ""), outputs=[chatbot, msg])

        gr.Markdown("---\n*NASA APOD API • NASA Mars Rover API • Groq LLaMA3 • Gradio*")

    return app


# ══════════════════════════════════════════
#  MAIN — START HERE
# ══════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("   🚀 SPACE EXPLORER AGENT")
    print("=" * 60)
    print(ARCHITECTURE)

    # Check keys
    if GROQ_API_KEY == "YOUR_GROQ_KEY_HERE":
        print("⚠️  WARNING: Set your GROQ_API_KEY on line 14!")
        print("   Get free key at https://console.groq.com\n")
    else:
        print("✅ Groq key found")
    print(f"✅ NASA key: {NASA_API_KEY}")
    print("\n🌐 Starting server...")
    print("👉 Open this in your browser: http://127.0.0.1:7860\n")

    app = build_ui()
    app.launch(
        server_name="127.0.0.1",
        server_port=7860,
        share=False,        # Set to True if you want a public link
        inbrowser=True      # Auto-opens browser
    )
