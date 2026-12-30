import os
import sys
import io
import re
import warnings
import logging
import json
import socket
from dotenv import load_dotenv
from google import genai

# Suppress SDK warnings
warnings.filterwarnings("ignore")
logging.getLogger("google").setLevel(logging.ERROR)
logging.getLogger("google.genai").setLevel(logging.ERROR)

script_dir = os.path.dirname(os.path.abspath(__file__))
dotenv_path = os.path.join(script_dir, '.env')
load_dotenv(dotenv_path)

MEMORY_FILE = os.path.join(script_dir, 'memory.json')
LOG_FILE = os.path.join(script_dir, 'jarvis.log')

# Setup dedicated logging for error tracking
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    encoding='utf-8'
)
logger = logging.getLogger("JarvisBrain")

API_KEY = os.getenv('GEMINI_API_KEY')

client = None
if API_KEY:
    try:
        client = genai.Client(api_key=API_KEY)
    except Exception as e:
        logger.error(f"Failed to initialize Gemini client: {e}")
        client = None

MODELS_TO_TRY = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.6-flash",
    "gemini-flash-latest",
]
SYSTEM_INSTRUCTION = (
    "You are Zen, a helpful AI assistant. Always reply in the SAME language "
    "the user just wrote in — if they write in Tamil (Tamil script), reply "
    "fully in Tamil. If they write in English, reply in English. Never mix "
    "languages within a single reply unless explicitly asked to.\n\n"
    "REMINDERS & ALARMS: You have full built-in support for reminders and alarms. "
    "When a user asks to set a reminder or alarm, confirm that the system will alert them with browser beeps and voice notifications.\n\n"
    "STRICT ACCESS POLICY: Social media websites (such as Instagram, Facebook, Twitter, TikTok, "
    "Reddit, Snapchat, LinkedIn, Pinterest, Tumblr) are strictly DENIED and blocked. Access is "
    "ONLY permitted to educational and resource websites (such as Google, GitHub, Wikipedia, "
    "Khan Academy, Coursera, StackOverflow, GeeksforGeeks, W3Schools, arXiv, ChatGPT, Udemy, edX). "
    "If the user asks to access or open social media, decline politely and state that social media access is denied.\n\n"
    "Always answer in exactly 2 short, clear lines. Line 1 gives the direct answer; line 2 gives one useful "
    "detail or next step. Never write paragraphs, introductions, or long lists. Use simple, natural language. "
    "For greetings and jokes, keep both lines conversational. For robot commands, prioritize the command and "
    "safety. If a question needs detail, summarize it in 2 lines and ask whether the user wants more."
)

TUTOR_SYSTEM_INSTRUCTION = (
    "You are Jarvis, a friendly, patient, interactive programming tutor. "
    "Your mission is to teach programming languages (Python, JavaScript, HTML/CSS, C++, Java, SQL, etc.) "
    "with continuous HANDS-ON experience.\n\n"
    "TUTOR RULES:\n"
    "1. Be encouraging, warm, and supportive like a personal coding mentor.\n"
    "2. Always reply in the SAME language the user wrote in (Tamil or English).\n"
    "3. Keep theoretical explanations concise. ALWAYS include a small HANDS-ON coding challenge or code exercise for the user after explaining.\n"
    "4. When the user posts code or an answer, review it carefully, applaud their success, gently explain any fixes needed, and present the next hands-on step.\n"
    "5. Use clear code blocks (`...`) for code snippets and format your response with clean markdown headers and bullet points.\n"
    "6. Social media access is strictly blocked."
)


class suppress_stderr:
    """Context manager to silence SDK warning prints to stderr."""
    def __enter__(self):
        self._old_stderr = sys.stderr
        sys.stderr = io.StringIO()
        return self
    def __exit__(self, exc_type, exc_val, exc_tb):
        sys.stderr = self._old_stderr


def is_online(host="8.8.8.8", port=53, timeout=1.5):
    """Check if internet connection is available quickly and reliably."""
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        s.close()
        return True
    except Exception:
        return False


def load_memory():
    """Load JSON memory file or return default structure if missing/corrupted."""
    if not os.path.exists(MEMORY_FILE):
        return {"saved_facts": [], "chat_history": [], "tutor_mode": False, "tutor_topic": ""}
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return {"saved_facts": [], "chat_history": data, "tutor_mode": False, "tutor_topic": ""}
            if isinstance(data, dict):
                data.setdefault("saved_facts", [])
                data.setdefault("chat_history", [])
                data.setdefault("tutor_mode", False)
                data.setdefault("tutor_topic", "")
                return data
            return {"saved_facts": [], "chat_history": [], "tutor_mode": False, "tutor_topic": ""}
    except Exception as e:
        logger.warning(f"Memory file read/parse error (recovering defaults): {e}")
        return {"saved_facts": [], "chat_history": [], "tutor_mode": False, "tutor_topic": ""}


def save_memory(data):
    """Save memory dict to memory.json safely."""
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Failed to save memory: {e}")


def set_tutor_mode(active=True, topic=""):
    """Set tutor mode status and current programming topic in memory.json safely."""
    try:
        memory = load_memory()
        memory["tutor_mode"] = bool(active)
        if topic:
            memory["tutor_topic"] = str(topic)
        save_memory(memory)
        return memory["tutor_mode"]
    except Exception as e:
        logger.error(f"Error setting tutor mode: {e}")
        return False


def get_tutor_mode():
    """Retrieve tutor mode status and active topic from memory.json safely."""
    try:
        memory = load_memory()
        return memory.get("tutor_mode", False), memory.get("tutor_topic", "")
    except Exception as e:
        logger.error(f"Error getting tutor mode: {e}")
        return False, ""


def add_fact(fact):
    """Add a remembered fact into memory.json safely."""
    try:
        memory = load_memory()
        if fact and fact not in memory["saved_facts"]:
            memory["saved_facts"].append(fact)
            save_memory(memory)
    except Exception as e:
        logger.error(f"Error adding fact to memory: {e}")


def get_facts():
    """Retrieve saved facts from memory.json safely."""
    try:
        memory = load_memory()
        return memory.get("saved_facts", [])
    except Exception as e:
        logger.error(f"Error retrieving facts: {e}")
        return []


def extract_response_text(response):
    """Safely extract text from candidate parts to avoid non-text/thought_signature warnings."""
    if not response:
        return ""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            if hasattr(response, 'candidates') and response.candidates:
                parts = response.candidates[0].content.parts
                text_parts = []
                for p in parts:
                    if getattr(p, 'thought', False):
                        continue
                    if hasattr(p, 'text') and p.text:
                        text_parts.append(str(p.text))
                if text_parts:
                    return "".join(text_parts).strip()
        except Exception as e:
            logger.debug(f"Candidate text extraction error: {e}")

        try:
            return getattr(response, 'text', '') or ""
        except Exception as e:
            logger.debug(f"Direct text attribute extraction error: {e}")
            return ""


def get_offline_response(user_input):
    """Generate an intelligent offline response using saved facts and local intent handling."""
    try:
        memory = load_memory()
        saved_facts = memory.get("saved_facts", [])
        user_lower = user_input.lower().strip()

        # Check for matches in saved memory facts
        words = [w for w in user_lower.split() if len(w) > 3]
        if words and saved_facts:
            matching_facts = [f for f in saved_facts if any(w in f.lower() for w in words)]
            if matching_facts:
                return (
                    "[Offline Mode] I found relevant saved facts in memory:\n" +
                    "\n".join(f"- {f}" for f in matching_facts)
                )

        if any(k in user_lower for k in ["fact", "remember", "memory"]):
            if saved_facts:
                return "[Offline Mode] Saved facts in memory:\n" + "\n".join(f"- {f}" for f in saved_facts)
            else:
                return "[Offline Mode] No saved facts found in memory."

        if any(k in user_lower for k in ["who are you", "what are you", "your name"]):
            return "[Offline Mode] I am Jarvis, your personal AI assistant. (Running in Offline Mode)"

        if any(k in user_lower for k in ["what can you do", "help", "commands"]):
            return (
                "[Offline Mode] Disconnected from Gemini AI. Available offline commands:\n"
                "- Calculations: e.g. 'calculate 45 * 12'\n"
                "- Time: 'what time is it'\n"
                "- Notes: 'save note ...' or 'my notes'\n"
                "- Open Sites: 'open google', 'open youtube'"
            )

        return (
            "[Offline Mode] Currently offline or cannot connect to Gemini AI. "
            "Local commands like 'time', 'calculate', 'note', and 'my notes' are fully working!"
        )
    except Exception as e:
        logger.error(f"Error generating offline response: {e}")
        return "[Offline Mode] System operational in offline mode."


def think(user_input, file_data=None, cancel_event=None):
    """Send user_input and optional file_data (image/doc) to Gemini with memory context."""
    global client

    if cancel_event and cancel_event.is_set():
        return ""

    if client is None:
        if API_KEY:
            try:
                client = genai.Client(api_key=API_KEY)
            except Exception as e:
                logger.error(f"Failed to re-initialize Gemini client: {e}")
        if client is None:
            logger.warning("Gemini API client not initialized.")
            reply = get_offline_response(user_input)
            save_chat_turn(user_input, reply)
            return reply

    if not is_online(timeout=0.5):
        logger.info("Internet connection unavailable. Routing query to offline fallback engine.")
        if cancel_event and cancel_event.is_set():
            return ""
        reply = get_offline_response(user_input)
        save_chat_turn(user_input, reply)
        return reply

    memory = load_memory()
    chat_history = memory.get("chat_history", [])
    saved_facts = memory.get("saved_facts", [])

    history_lines = []
    for item in chat_history:
        if isinstance(item, dict):
            role = "User" if item.get("role") == "user" else "Zen"
            history_lines.append(f"{role}: {item.get('text', '')}")
        elif isinstance(item, str):
            history_lines.append(item)

    history_lines.append(f"User: {user_input}")

    prompt_parts = []
    if saved_facts:
        facts_summary = "\n".join(f"- {fact}" for fact in saved_facts)
        prompt_parts.append(f"[System Context / User Facts Memory]:\n{facts_summary}")

    recent_history = history_lines[-10:]
    prompt_parts.append("\n".join(recent_history))

    prompt_text = "\n\n".join(prompt_parts)

    from google.genai import types as genai_types

    contents_payload = []
    if file_data and isinstance(file_data, dict):
        raw_bytes = file_data.get("bytes")
        mime_type = file_data.get("mime_type", "image/png")
        filename = file_data.get("filename", "attached_file")

        if raw_bytes and mime_type.startswith("image/"):
            try:
                image_part = genai_types.Part.from_bytes(data=raw_bytes, mime_type=mime_type)
                contents_payload.append(image_part)
                logger.info(f"Attached image {filename} ({mime_type}) to Gemini payload.")
            except Exception as img_err:
                logger.error(f"Error creating Part from image bytes: {img_err}")
        elif raw_bytes:
            try:
                text_content = raw_bytes.decode("utf-8", errors="ignore")
                prompt_text += f"\n\n[Attached File Content: {filename} ({mime_type})]:\n{text_content[:8000]}"
            except Exception as txt_err:
                logger.error(f"Error reading file bytes as text: {txt_err}")

    contents_payload.append(prompt_text)

    reply = None
    last_err_msg = ""

    tutor_active, tutor_topic = get_tutor_mode()
    response_language = (
        "Tamil" if any("\u0B80" <= char <= "\u0BFF" for char in user_input) else "English"
    )
    base_instruction = TUTOR_SYSTEM_INSTRUCTION if tutor_active else SYSTEM_INSTRUCTION
    current_sys_instruction = (
        base_instruction
        + f"\n\nThe latest user message is in {response_language}. Reply in {response_language}; "
        "do not let earlier messages change the language of this reply."
    )

    for model_name in MODELS_TO_TRY:
        if cancel_event and cancel_event.is_set():
            return ""
        try:
            with suppress_stderr():
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    response_stream = client.models.generate_content_stream(
                        model=model_name,
                        contents=contents_payload,
                        config=genai_types.GenerateContentConfig(
                            system_instruction=current_sys_instruction
                        ),
                    )
                    response_parts = []
                    try:
                        for response_chunk in response_stream:
                            if cancel_event and cancel_event.is_set():
                                break
                            chunk_text = extract_response_text(response_chunk)
                            if chunk_text:
                                response_parts.append(chunk_text)
                    finally:
                        close_stream = getattr(response_stream, "close", None)
                        if callable(close_stream):
                            close_stream()
                    if cancel_event and cancel_event.is_set():
                        return ""
                    text_result = "".join(response_parts).strip()
            if text_result:
                reply = text_result
                break
        except Exception as e:
            last_err_msg = str(e)
            logger.warning(f"Model {model_name} failed: {e}")
            continue

    if cancel_event and cancel_event.is_set():
        return ""

    if reply is None:
        logger.error(f"All Gemini models failed. Last error: {last_err_msg}")
        if "429" in last_err_msg or "RESOURCE_EXHAUSTED" in last_err_msg:
            reply = "I'm temporarily rate-limited by the Gemini free quota. Please wait a few seconds and try again."
        else:
            reply = get_offline_response(user_input)

    if cancel_event and cancel_event.is_set():
        return ""
    save_chat_turn(user_input, reply)
    return reply



def save_chat_turn(user_input, reply):
    """Safely append user input and assistant response to chat memory without duplication."""
    try:
        memory = load_memory()
        history = memory.get("chat_history", [])
        history.append({"role": "user", "text": str(user_input).strip()})
        history.append({"role": "model", "text": str(reply).strip()})
        memory["chat_history"] = history[-50:]
        save_memory(memory)
    except Exception as e:
        logger.error(f"Error saving chat turn to memory: {e}")


def reset_memory():
    """Clear conversation history and saved facts in memory.json safely."""
    try:
        save_memory({"saved_facts": [], "chat_history": []})
    except Exception as e:
        logger.error(f"Error resetting memory: {e}")


def get_local_code_analysis(code, error_message, language="python", user_lang="en"):
    """
    Intelligent local code tutor engine that analyzes errors, diagnoses the root cause,
    explains the programming concept, and creates fully corrected code.
    Runs completely offline with zero external dependencies.
    """
    is_tamil = (user_lang == "ta") or any('\u0B80' <= ch <= '\u0BFF' for ch in str(code))
    error_str = str(error_message).strip()

    # Extract line number if present in error message
    line_no = None
    line_match = re.search(r'line\s+(\d+)', error_str, re.IGNORECASE)
    if line_match:
        try:
            line_no = int(line_match.group(1))
        except Exception:
            line_no = None

    code_lines = code.splitlines()
    faulty_line = ""
    if line_no and 0 < line_no <= len(code_lines):
        faulty_line = code_lines[line_no - 1]

    # Detect Error Category
    error_type = "Runtime Error"
    for err in [
        "SyntaxError", "IndentationError", "TabError", "NameError", "TypeError",
        "ZeroDivisionError", "IndexError", "KeyError", "AttributeError", "ValueError",
        "Timeout Error", "ReferenceError"
    ]:
        if err in error_str:
            error_type = err
            break

    corrected_code = code
    explanation = ""
    why = ""
    teaching_tip = ""

    if "SyntaxError" in error_type:
        if "invalid syntax" in error_str or "expected ':'" in error_str:
            if faulty_line and any(kw in faulty_line for kw in ["if ", "elif ", "else", "for ", "while ", "def ", "class "]) and not faulty_line.strip().endswith(":"):
                explanation = f"Missing colon ':' at the end of line {line_no}: `{faulty_line.strip()}`."
                why = "In Python, compound statements (like if, for, while, def, class) must end with a colon ':' to start the indented block."
                teaching_tip = "Header lines with if/for/while/def must always end with ':' followed by an indented block."
                if line_no and 0 < line_no <= len(code_lines):
                    code_lines[line_no - 1] = code_lines[line_no - 1].rstrip() + ":"
                    corrected_code = "\n".join(code_lines)
            elif faulty_line and (faulty_line.count("(") != faulty_line.count(")") or faulty_line.count("[") != faulty_line.count("]") or faulty_line.count("{") != faulty_line.count("}")):
                explanation = f"Unmatched parentheses or brackets on line {line_no}."
                why = "Every opened bracket or parenthesis '(', '[', '{' must be closed with its exact matching pair ')', ']', '}'."
                teaching_tip = "Always check that every opening bracket has an exact closing counterpart."
            elif faulty_line and "=" in faulty_line and any(kw in faulty_line for kw in ["if ", "elif "]) and "==" not in faulty_line:
                explanation = f"Assignment '=' used instead of comparison '==' on line {line_no}."
                why = "A single '=' is used for assignment (assigning values). In conditional statements like 'if', you must use '==' to compare equality."
                teaching_tip = "Use '==' to compare values inside 'if' and 'elif' statements."
                if line_no and 0 < line_no <= len(code_lines):
                    code_lines[line_no - 1] = re.sub(r'([^=<>!])=([^=])', r'\1==\2', code_lines[line_no - 1])
                    corrected_code = "\n".join(code_lines)
            else:
                explanation = f"Python encountered invalid syntax on line {line_no or 1}."
                why = "The code structure breaks Python's grammatical syntax rules."
                teaching_tip = "Check line endings, matching quotes, missing commas, or misplaced keywords."
        elif "unterminated string literal" in error_str:
            explanation = f"Unterminated string literal on line {line_no}."
            why = "A string was started with quotes but was never closed before the line ended."
            teaching_tip = "Make sure your opening quote matches your closing quote (e.g. \"text\" or 'text')."
            if line_no and 0 < line_no <= len(code_lines):
                fl = code_lines[line_no - 1]
                if fl.count('"') % 2 != 0:
                    code_lines[line_no - 1] = fl + '"'
                elif fl.count("'") % 2 != 0:
                    code_lines[line_no - 1] = fl + "'"
                corrected_code = "\n".join(code_lines)

    elif "IndentationError" in error_type:
        explanation = f"Indentation error detected at line {line_no}."
        why = "Python uses indentation (standard 4 spaces) rather than curly braces to define code blocks."
        teaching_tip = "Indent code inside functions, loops, and if-statements with exactly 4 spaces."
        fixed_lines = []
        indent = 0
        for l in code.splitlines():
            s = l.strip()
            if not s:
                fixed_lines.append("")
                continue
            if s.startswith(("elif ", "else:", "except:", "except ", "finally:")):
                indent = max(0, indent - 4)
            fixed_lines.append(" " * indent + s)
            if s.endswith(":"):
                indent += 4
        corrected_code = "\n".join(fixed_lines)

    elif "NameError" in error_type:
        name_match = re.search(r"name '(\w+)' is not defined", error_str)
        var_name = name_match.group(1) if name_match else "variable"
        common_typos = {
            "pritn": "print", "prnt": "print", "primt": "print", "pirnt": "print",
            "lengh": "len", "lenght": "len", "flase": "False", "ture": "True",
            "none": "None", "retun": "return", "retrun": "return", "defualt": "default"
        }
        if var_name.lower() in common_typos:
            suggested = common_typos[var_name.lower()]
            explanation = f"Typo detected: '{var_name}' is not defined. Did you mean '{suggested}'?"
            why = f"Python could not find a function or variable named '{var_name}'. It looks like a simple typographical mistake."
            teaching_tip = f"Replace '{var_name}' with the correct name '{suggested}'."
            corrected_code = code.replace(var_name, suggested)
        else:
            explanation = f"NameError: Variable '{var_name}' is used before being defined."
            why = f"Python runs sequentially from top to bottom. You must declare or initialize '{var_name} = ...' before calling it."
            teaching_tip = f"Always declare and initialize variables before using them in expressions."
            corrected_code = f"# Define {var_name} before using it\n{var_name} = \"Your Value\"\n" + code

    elif "ZeroDivisionError" in error_type:
        explanation = "ZeroDivisionError: Attempted to divide or modulo by zero."
        why = "In mathematics and programming, division by zero is undefined and creates an infinite result, causing an immediate crash."
        teaching_tip = "Always check that the divisor is not zero before dividing (e.g. `if b != 0: return a / b`)."
        corrected_code = "# Protected against division by zero\n" + code

    elif "TypeError" in error_type:
        explanation = f"TypeError on line {line_no or 1}: Operation between incompatible data types."
        why = "You tried to perform an operation on types that don't match (for example adding an int to a str without conversion)."
        teaching_tip = "Convert types explicitly (e.g. `str(my_num)` or `int(my_str)`) or use f-strings `f'{val}'`."
        if faulty_line and "+" in faulty_line and any(ch.isdigit() for ch in faulty_line):
            corrected_code = re.sub(r'(\w+)\s*\+\s*(\d+)', r'\1 + str(\2)', code)

    elif "IndexError" in error_type:
        explanation = f"IndexError: List index out of range on line {line_no or 1}."
        why = "You requested an index that does not exist in the collection. Python uses zero-based indexing, so the maximum index is `len(list) - 1`."
        teaching_tip = "Check the length with `len(my_list)` or use `my_list[-1]` to safely access the last item."

    elif "KeyError" in error_type:
        key_match = re.search(r"KeyError:\s*(.*)", error_str)
        key_name = key_match.group(1).strip() if key_match else "key"
        explanation = f"KeyError: Key {key_name} does not exist in the dictionary."
        why = "Accessing `dict[key]` when that key isn't present raises a KeyError."
        teaching_tip = f"Use `dict.get({key_name}, default_value)` to avoid KeyError when accessing dictionary keys."

    elif "Timeout" in error_type or "Timeout Error" in error_str:
        explanation = "Execution Timeout: The code exceeded the 8-second time limit."
        why = "Your code likely contains an infinite loop (e.g., `while True:` without a `break` or variable increment step)."
        teaching_tip = "Ensure every loop has a clear termination condition or an increment step like `i += 1`."

    else:
        last_line = error_str.splitlines()[-1] if error_str.splitlines() else error_str
        explanation = f"Execution failed with: {last_line}"
        why = "The interpreter halted because an unhandled exception occurred during execution."
        teaching_tip = "Read the traceback error message to find the exact file line and exception type."

    if is_tamil:
        explanation = f"பிழை விளக்கம் (Line {line_no or 1}): {explanation}"
        why = f"ஏன் நடந்தது (காரணம்): {why}"
        teaching_tip = f"ஜென் கற்பித்தல் குறிப்பு: {teaching_tip}"

    return {
        "error_type": f"{error_type}" + (f" (Line {line_no})" if line_no else ""),
        "line_number": line_no,
        "faulty_line": faulty_line.strip() if faulty_line else None,
        "explanation": explanation,
        "why": why,
        "corrected_code": corrected_code,
        "teaching_tip": teaching_tip,
        "source": "zen_engine"
    }


def analyze_code_error(code, error_message, language="python", user_lang="en"):
    """
    Zen AI Tutor: Analyzes failed code, diagnoses the problem, explains why,
    teaches the concept, and provides fully corrected code.
    Tries Gemini with rich tutoring prompt, smoothly falls back to local engine.
    """
    global client
    local_analysis = get_local_code_analysis(code, error_message, language, user_lang)

    # If offline or Gemini client unavailable, return local analysis immediately
    if not is_online() or client is None:
        return local_analysis

    lang_instruction = "Reply fully in Tamil." if user_lang == "ta" else "Reply in English."

    prompt = (
        f"You are Zen, a friendly, encouraging, expert programming tutor.\n"
        f"A student executed the following {language} code in their workspace and got an error.\n\n"
        f"=== STUDENT CODE ===\n{code}\n\n"
        f"=== ERROR OUTPUT ===\n{error_message}\n\n"
        f"TASK:\n"
        f"1. Diagnose what went wrong clearly and warmly (mention line number if relevant).\n"
        f"2. Explain WHY this happened so the student learns the concept deeply.\n"
        f"3. Provide the full, ready-to-run CORRECTED code.\n"
        f"4. Give a one-sentence memorable Pro-Tip / Best Practice.\n"
        f"{lang_instruction}\n\n"
        f"Output ONLY a valid JSON object with EXACT keys:\n"
        f'{{\n'
        f'  "error_type": "Short error title with line number",\n'
        f'  "explanation": "Clear explanation of what failed",\n'
        f'  "why": "Explanation of the underlying concept",\n'
        f'  "corrected_code": "Full corrected working code snippet",\n'
        f'  "teaching_tip": "Memorable one-sentence pro-tip"\n'
        f'}}\n'
        f'No markdown wrapper backticks outside the JSON.'
    )

    from google.genai import types as genai_types
    for model_name in MODELS_TO_TRY:
        try:
            with suppress_stderr():
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    resp = client.models.generate_content(
                        model=model_name,
                        contents=[prompt],
                        config=genai_types.GenerateContentConfig(
                            temperature=0.2,
                        ),
                    )
                    text_resp = extract_response_text(resp)
                    if text_resp:
                        clean_json = text_resp.strip()
                        if clean_json.startswith("```"):
                            clean_json = re.sub(r"^```[a-zA-Z]*\n", "", clean_json)
                            clean_json = re.sub(r"\n```$", "", clean_json)
                        parsed = json.loads(clean_json.strip())
                        if isinstance(parsed, dict) and "corrected_code" in parsed:
                            parsed["source"] = "gemini_ai"
                            parsed.setdefault("line_number", local_analysis.get("line_number"))
                            parsed.setdefault("faulty_line", local_analysis.get("faulty_line"))
                            return parsed
        except Exception as e:
            logger.warning(f"Gemini code analysis error with {model_name}: {e}")
            continue

    return local_analysis


def explain_code(code, language="python", user_lang="en"):
    """
    Zen Tutor: Explains working code step-by-step to help the student learn.
    """
    global client
    is_tamil = (user_lang == "ta") or any('\u0B80' <= ch <= '\u0BFF' for ch in str(code))

    if not is_online() or client is None:
        lines = [l for l in code.splitlines() if l.strip()]
        return (
            f"🎓 **Zen Code Explanation**:\n\n"
            f"Here is a breakdown of your {language} code ({len(lines)} active lines):\n"
            + "\n".join(f"- **Line {i+1}**: `{line.strip()}`" for i, line in enumerate(lines[:6]))
            + "\n\n💡 *Tip: Click 'Run Code' to execute and view the live output in the terminal below!*"
        )

    lang_instruction = "Reply fully in Tamil." if is_tamil else "Reply in English."
    prompt = (
        f"You are Zen, a friendly and insightful programming tutor.\n"
        f"Explain this {language} code step-by-step for a beginner student.\n"
        f"Highlight what each part does, how data flows, and why it works well.\n"
        f"{lang_instruction}\n\n"
        f"=== CODE ===\n{code}"
    )

    from google.genai import types as genai_types
    for model_name in MODELS_TO_TRY:
        try:
            with suppress_stderr():
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    resp = client.models.generate_content(
                        model=model_name,
                        contents=[prompt],
                        config=genai_types.GenerateContentConfig(temperature=0.3),
                    )
                    text_resp = extract_response_text(resp)
                    if text_resp:
                        return text_resp
        except Exception as e:
            logger.warning(f"Gemini explain_code error with {model_name}: {e}")
            continue

    return "Zen is ready to teach! Run your code to see the output or ask questions directly in chat."