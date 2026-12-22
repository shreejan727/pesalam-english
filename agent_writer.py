"""Keyless lesson planning in a disposable, read-only Actions job."""
import base64
import json
import os
from pathlib import Path
import subprocess
import tempfile

import lessons
import locations
import planner

MODEL = "opencode/deepseek-v4.1-flash-free"


def answer(stdout):
    parts = []
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "text":
            parts.append(event["part"]["text"])
        elif event.get("type") == "error":
            raise RuntimeError("CLI provider rejected the request")
    result = "".join(parts).strip().removeprefix("```json").removeprefix("```").removesuffix("```")
    return json.loads(result)


def encode(style, data):
    return base64.b64encode(json.dumps([style, data], ensure_ascii=False).encode()).decode()


def unpack(encoded, history, fmt, requested):
    if len(encoded) > 32000:
        raise ValueError("Oversized plan")
    style, data = json.loads(base64.b64decode(encoded, validate=True))
    if style not in lessons.STYLES or requested not in ("auto", style):
        raise ValueError("Unexpected lesson style")
    if data["scene"] not in locations.POOLS.get(style, locations.GENERAL):
        raise ValueError("Unexpected scene")
    if data.get("shot", "reaction") not in ("reaction", "payoff", "opening"):
        raise ValueError("Unexpected shot")
    return style, data, lessons.validate(data, fmt, style, history)


def plan():
    history = json.loads(Path("used.json").read_text())
    fmt = os.environ["POST_FORMAT"]
    requested = os.environ["LESSON_STYLE"]
    style = lessons.choose(history, fmt, requested)
    topic = planner.current(history, fmt) if requested == "auto" else None
    if topic:
        _, style, place, brief = topic
    else:
        place = locations.pick(history, fmt, style)
        brief = ""
    with tempfile.TemporaryDirectory() as tmp:
        env = {"PATH": os.environ["PATH"], "HOME": tmp, "NO_COLOR": "1",
               "OPENCODE_DISABLE_AUTOUPDATE": "true",
               "OPENCODE_CONFIG_CONTENT": json.dumps({"permission": {"*": "deny"},
                   "enabled_providers": ["opencode"], "share": "disabled",
                   "model": MODEL, "small_model": MODEL})}

        def run(*args):
            return subprocess.run(["opencode", *args], cwd=tmp, env=env, timeout=45 if args[0]=="models" else 190,
                                  capture_output=True, text=True, check=True).stdout

        if MODEL not in run("models", "opencode").splitlines():
            print("::notice::Free DeepSeek CLI model not listed. Using fallback.")
            return

        print("::notice::Free DeepSeek present in OpenCode model list")
        attempts = 0

        def write(prompt):
            nonlocal attempts
            attempts += 1
            if attempts > 2:
                raise RuntimeError("Agent retry limit")
            if fmt == "reel":
                prompt += ("\nAdd a shot field with one of: reaction (close on turns 2 and 3), "
                           "payoff (close on turn 4), or opening (close on turn 1). "
                           "Select the cut that best supports the punchline.")

            return answer(run("run", "--model", MODEL, "--format", "json",
                              "Respond with only the lesson JSON. Do not use tools. " + prompt))

        data, _ = lessons.generate(write, history, fmt, style, brief, place)
        encoded = encode(style, data)
        unpack(encoded, history, fmt, requested)
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            print("plan=" + encoded, file=output)
        print("::notice::Keyless script validated via " + MODEL)


if __name__ == "__main__":
    try:
        plan()
    except subprocess.TimeoutExpired as exc:
        print(f"::notice::OpenCode {exc.cmd[1]} timed out. Using fallback.")
    except (RuntimeError, ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError) as exc:
        print(f"::notice::OpenCode CLI unavailable ({type(exc).__name__}). Using fallback.")
