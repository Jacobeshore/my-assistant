"""THE BRAIN: text in, text out.

Every brain has the same two methods, so the rest of the program never needs
to know which one it's using. To add your own, write a class with:
    ask(text)          -> yields pieces of the reply as they arrive
    use(model)         -> switches model
"""
import json
import os
import subprocess
import urllib.request


class BrainError(Exception):
    pass


class ClaudeCodeBrain:
    """Uses the Claude Code you already have, signed in with your plan.

    Starting Claude Code is slow, so we start it once and keep it open,
    sending each message as one line of JSON.
    """

    def __init__(self, system_prompt, model):
        self.system_prompt = system_prompt
        self.model = model
        self.session_id = None
        self.process = None
        self._start()

    def _start(self):
        command = [
            "claude", "-p",
            "--input-format", "stream-json",
            "--output-format", "stream-json",
            "--include-partial-messages", "--verbose",
            "--model", self.model,
            "--system-prompt", self.system_prompt,
            # Safety: web search is the only tool it has.
            "--tools", "WebSearch",
            "--allowedTools", "WebSearch",
            "--permission-mode", "dontAsk",
            # Speed: skip your other Claude Code settings and connectors.
            "--strict-mcp-config", "--setting-sources", "",
        ]
        if self.session_id:
            command += ["--resume", self.session_id]

        # Without an API key in view, Claude Code uses your plan's login.
        env = dict(os.environ)
        env.pop("ANTHROPIC_API_KEY", None)
        env.pop("ANTHROPIC_AUTH_TOKEN", None)

        try:
            with open("brain_errors.log", "a") as log:
                self.process = subprocess.Popen(
                    command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=log, text=True, bufsize=1, env=env)
        except FileNotFoundError:
            raise BrainError("Claude Code isn't installed, or Terminal can't find it.")

    def ask(self, text):
        if self.process.poll() is not None:   # it closed, so reopen it
            self._start()
        message = {"type": "user", "message": {"role": "user", "content": text}}
        try:
            self.process.stdin.write(json.dumps(message) + "\n")
            self.process.stdin.flush()
        except BrokenPipeError:
            raise BrainError("Claude Code closed. Details are in brain_errors.log.")

        for line in self.process.stdout:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            self.session_id = event.get("session_id") or self.session_id

            if event.get("type") == "stream_event":
                delta = event["event"].get("delta", {})
                if delta.get("type") == "text_delta":
                    yield delta["text"]
            elif event.get("type") == "result":
                if event.get("is_error"):
                    raise BrainError(event.get("result") or "Claude Code reported an error.")
                return
        raise BrainError("Claude Code stopped early. Details are in brain_errors.log.")

    def use(self, model):
        self.close()
        self.model = model
        self._start()       # --resume keeps the conversation going

    def close(self):
        if self.process and self.process.poll() is None:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()


class OllamaBrain:
    """A model on your own Mac or server, through Ollama."""

    def __init__(self, system_prompt, model, url):
        self.model = model
        self.url = url.rstrip("/") + "/api/chat"
        self.history = [{"role": "system", "content": system_prompt}]

    def ask(self, text):
        messages = self.history + [{"role": "user", "content": text}]
        body = json.dumps({"model": self.model, "messages": messages,
                           "stream": True, "think": False}).encode()
        request = urllib.request.Request(
            self.url, body, {"Content-Type": "application/json"})
        reply = ""
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                for line in response:
                    event = json.loads(line)
                    if event.get("error"):
                        raise BrainError(event["error"])
                    piece = event.get("message", {}).get("content", "")
                    reply += piece
                    if piece:
                        yield piece
        except OSError as error:
            raise BrainError(f"Couldn't reach Ollama: {error}")
        self.history = messages + [{"role": "assistant", "content": reply}]

    def use(self, model):
        self.model = model

    def close(self):
        pass


def make_brain(config, system_prompt):
    if config["brain"] == "ollama":
        return OllamaBrain(system_prompt, config["ollama_model"], config["ollama_url"])
    if config["brain"] == "claude_code":
        return ClaudeCodeBrain(system_prompt, config["fast_model"])
    raise BrainError(f"Unknown brain in config.toml: {config['brain']}")
