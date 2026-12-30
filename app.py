import os
import io
import sys
import re
import time
import threading
import uuid
import subprocess
import tempfile
from flask import Flask, request, jsonify, render_template, send_from_directory, send_file
import main as jarvis_main
import brain
import reminders

frontend_dist = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend", "dist")

app = Flask(__name__, static_folder=frontend_dist, static_url_path="")
active_chat_requests = {}
active_chat_requests_lock = threading.Lock()

@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS, PUT, DELETE"
    return response



@app.route("/")
def home():
    if os.path.exists(os.path.join(frontend_dist, "index.html")):
        return send_from_directory(frontend_dist, "index.html")
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json() or {}
    user_message = data.get("message", "")
    file_attachment = data.get("file", None)
    request_id = data.get("request_id")
    if not isinstance(request_id, str) or not request_id:
        request_id = uuid.uuid4().hex
    cancel_event = threading.Event()
    with active_chat_requests_lock:
        active_chat_requests[request_id] = cancel_event

    try:
        file_data = None
        if file_attachment and isinstance(file_attachment, dict):
            try:
                import base64
                b64_str = file_attachment.get("data", "")
                if "," in b64_str:
                    b64_str = b64_str.split(",", 1)[1]
                raw_bytes = base64.b64decode(b64_str)
                file_data = {
                    "bytes": raw_bytes,
                    "mime_type": file_attachment.get("mime_type", "image/png"),
                    "filename": file_attachment.get("filename", "attachment")
                }
            except Exception as e:
                print(f"Error decoding base64 file attachment: {e}")

        if not user_message and not file_data:
            return jsonify({"reply": "I didn't receive anything."})

        command = user_message.lower().strip() if user_message else "please describe this attached file/image"
        reply = jarvis_main.respond(command, file_data=file_data, cancel_event=cancel_event)

        if cancel_event.is_set():
            return jsonify({"cancelled": True, "reply": ""})
        if reply is None:
            reply = "Goodbye! (Note: closing this chat won't stop the server.)"

        return jsonify({"reply": reply})
    finally:
        with active_chat_requests_lock:
            if active_chat_requests.get(request_id) is cancel_event:
                del active_chat_requests[request_id]


@app.route("/api/chat/cancel", methods=["POST"])
def cancel_chat():
    data = request.get_json() or {}
    request_id = data.get("request_id")
    if not isinstance(request_id, str) or not request_id:
        return jsonify({"error": "A request_id is required."}), 400

    with active_chat_requests_lock:
        cancel_event = active_chat_requests.get(request_id)
    if cancel_event is None:
        return jsonify({"cancelled": False}), 404

    cancel_event.set()
    return jsonify({"cancelled": True})



@app.route("/api/status", methods=["GET"])
def get_status():
    try:
        online = brain.is_online()
        facts = brain.get_facts()
        active_reminders = [r for r in reminders.load_reminders() if not r.get("done")]
        tutor_mode, tutor_topic = brain.get_tutor_mode() if hasattr(brain, "get_tutor_mode") else (False, "")
        return jsonify({
            "status": "online" if online else "offline",
            "online": online,
            "facts_count": len(facts),
            "reminders_count": len(active_reminders),
            "voice_supported": True,
            "tutor_mode": tutor_mode,
            "tutor_topic": tutor_topic
        })
    except Exception as e:
        return jsonify({"status": "error", "error": str(e)}), 500


@app.route("/reminders/check", methods=["GET"])
@app.route("/api/reminders/check", methods=["GET"])
def check_due_reminders_endpoint():
    due = reminders.check_due_reminders()
    return jsonify({"due": due})


@app.route("/api/reminders", methods=["GET", "POST"])
def api_reminders():
    if request.method == "POST":
        data = request.get_json() or {}
        command = data.get("command", "")
        if command:
            res = reminders.add_reminder(command)
            return jsonify({"result": res, "reminders": reminders.load_reminders()})
        return jsonify({"error": "No command provided"}), 400
    
    return jsonify({"reminders": reminders.load_reminders()})


@app.route("/api/notes", methods=["GET", "POST"])
def api_notes():
    if request.method == "POST":
        data = request.get_json() or {}
        note = data.get("note", "")
        if note:
            res = jarvis_main.save_note(note)
            return jsonify({"result": res})
        return jsonify({"error": "No note provided"}), 400

    notes_text = jarvis_main.read_notes("")
    return jsonify({"notes": notes_text})


@app.route("/api/clear-memory", methods=["POST"])
def clear_memory():
    brain.reset_memory()
    notes_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notes.txt")
    if os.path.exists(notes_file):
        try:
            with open(notes_file, "w", encoding="utf-8") as f:
                f.write("")
        except Exception as e:
            print(f"Error clearing notes file: {e}")
    return jsonify({"result": "Memory wiped clean."})


@app.route("/api/tts", methods=["GET", "POST"])
def api_tts():
    text = request.args.get("text") or (request.get_json() or {}).get("text", "")
    if not text:
        return jsonify({"error": "No text provided"}), 400

    clean_text = text.replace("[Offline Mode]", "").strip()
    is_tamil = any('\u0B80' <= ch <= '\u0BFF' for ch in clean_text)
    
    # Use Microsoft Neural Male Voices: ta-IN-ValluvarNeural (Tamil Male) & en-US-ChristopherNeural (English Male)
    voice = "ta-IN-ValluvarNeural" if is_tamil else "en-US-ChristopherNeural"

    try:
        import asyncio
        import edge_tts

        fp = io.BytesIO()

        async def _stream():
            communicate = edge_tts.Communicate(clean_text, voice)
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    fp.write(chunk["data"])

        asyncio.run(_stream())
        fp.seek(0)
        return send_file(fp, mimetype="audio/mpeg")
    except Exception as e:
        print(f"Edge-TTS male voice error: {e}, using gTTS fallback")
        try:
            from gtts import gTTS
            lang = 'ta' if is_tamil else 'en'
            tts = gTTS(text=clean_text, lang=lang)
            fp = io.BytesIO()
            tts.write_to_fp(fp)
            fp.seek(0)
            return send_file(fp, mimetype="audio/mpeg")
        except Exception as err:
            return jsonify({"error": str(err)}), 500



@app.route("/api/run-code", methods=["POST"])
def run_code():
    data = request.get_json() or {}
    code = data.get("code", "")
    language = data.get("language", "python").lower().strip()
    user_lang = data.get("user_lang", "en")
    auto_analyze = data.get("auto_analyze", True)

    if not code.strip():
        return jsonify({
            "success": False,
            "output": "",
            "error": "No code provided to execute.",
            "exit_code": 1,
            "execution_time": 0
        }), 400

    # Security check: Block hazardous system execution commands in educational sandbox
    dangerous_patterns = [
        r"os\.system\s*\(\s*['\"]rmdir",
        r"os\.system\s*\(\s*['\"]format",
        r"shutil\.rmtree\s*\(\s*['\"]c:",
        r"subprocess\.(Popen|run|call)\s*\(\s*\[?['\"]format",
    ]
    for pattern in dangerous_patterns:
        if re.search(pattern, code, re.IGNORECASE):
            return jsonify({
                "success": False,
                "output": "",
                "error": "Security Alert: Potentially hazardous system command is blocked in educational workspace.",
                "exit_code": 1,
                "execution_time": 0
            })

    start_time = time.time()
    stdout_text = ""
    stderr_text = ""
    exit_code = 0

    try:
        if language in ["python", "py"]:
            with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as tmp_file:
                tmp_file.write(code)
                tmp_path = tmp_file.name

            try:
                process = subprocess.run(
                    [sys.executable, "-u", tmp_path],
                    capture_output=True,
                    text=True,
                    timeout=8,
                    cwd=os.path.dirname(os.path.abspath(__file__))
                )
                stdout_text = process.stdout
                stderr_text = process.stderr
                exit_code = process.returncode
            finally:
                if os.path.exists(tmp_path):
                    try:
                        os.remove(tmp_path)
                    except Exception:
                        pass

        elif language in ["javascript", "js", "node"]:
            with tempfile.NamedTemporaryFile(mode="w", suffix=".js", delete=False, encoding="utf-8") as tmp_file:
                tmp_file.write(code)
                tmp_path = tmp_file.name

            try:
                process = subprocess.run(
                    ["node", tmp_path],
                    capture_output=True,
                    text=True,
                    timeout=8
                )
                stdout_text = process.stdout
                stderr_text = process.stderr
                exit_code = process.returncode
            except FileNotFoundError:
                stderr_text = "Node.js executable was not found on system path to run JavaScript."
                exit_code = 127
            finally:
                if os.path.exists(tmp_path):
                    try:
                        os.remove(tmp_path)
                    except Exception:
                        pass

        elif language in ["html", "html/css"]:
            stdout_text = "HTML / CSS rendered live in sandbox preview."
            stderr_text = ""
            exit_code = 0

        else:
            return jsonify({
                "success": False,
                "output": "",
                "error": f"Language '{language}' execution is not supported. Please select Python or JavaScript.",
                "exit_code": 1,
                "execution_time": 0
            }), 400

    except subprocess.TimeoutExpired:
        stderr_text = "Timeout Error: Code execution exceeded 8-second time limit (infinite loop or hanging process detected)."
        exit_code = 124
    except Exception as ex:
        stderr_text = f"Execution Exception: {str(ex)}"
        exit_code = 1

    execution_time = round(time.time() - start_time, 3)
    success = (exit_code == 0) and not stderr_text.strip()

    # Clean temporary path artifacts in stderr to show student clean filenames
    if stderr_text and 'tmp' in stderr_text:
        stderr_text = re.sub(r'File ".*?\.py",\s*', 'File "workspace.py", ', stderr_text)
        stderr_text = re.sub(r'File ".*?\.js",\s*', 'File "workspace.js", ', stderr_text)

    analysis = None
    if not success and auto_analyze:
        try:
            analysis = brain.analyze_code_error(code, stderr_text, language=language, user_lang=user_lang)
        except Exception as e:
            analysis = brain.get_local_code_analysis(code, stderr_text, language=language, user_lang=user_lang)

    return jsonify({
        "success": success,
        "output": stdout_text,
        "error": stderr_text,
        "exit_code": exit_code,
        "execution_time": execution_time,
        "zen_analysis": analysis
    })


@app.route("/api/explain-code", methods=["POST"])
def explain_code_endpoint():
    data = request.get_json() or {}
    code = data.get("code", "")
    language = data.get("language", "python")
    user_lang = data.get("user_lang", "en")

    if not code.strip():
        return jsonify({"explanation": "No code provided to explain."}), 400

    try:
        explanation = brain.explain_code(code, language=language, user_lang=user_lang)
        return jsonify({"explanation": explanation})
    except Exception as e:
        return jsonify({"explanation": f"Zen explanation unavailable: {e}"}), 500


# Catch-all route to serve Vite built assets or React routing
@app.route("/<path:path>")
def serve_static(path):
    if os.path.exists(os.path.join(frontend_dist, path)):
        return send_from_directory(frontend_dist, path)
    if os.path.exists(os.path.join(frontend_dist, "index.html")):
        return send_from_directory(frontend_dist, "index.html")
    return jsonify({"error": "Not found"}), 404


if __name__ == "__main__":
    print("\n==================================================")
    print("🚀 ZEN AI ASSISTANT IS LIVE!")
    print("👉 Open your browser at: http://localhost:5000")
    print("==================================================\n")
    import webbrowser
    webbrowser.open("http://localhost:5000")
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "0") == "1"
    )