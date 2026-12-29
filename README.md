# My Assistant

A personal AI assistant for the Mac terminal that answers questions using my own notes, and can listen and speak using speech models that run on my computer.

<!-- DEMO: record 20 to 30 seconds, then drag the video in right here using GitHub's editor. -->

```
You: /lift squat 115 3x8
  Saved. Progress noted.

You: What did I last squat?
  [looked up: Gym; gym log]

Friend: You last squatted 115 pounds for 3 sets of 8, according to your notes
from today, December 28, 2026. Next leg day, try starting at 125 for 3 sets
of 6 to 8.
```

The answer combines two of my files: a workout log that the `/lift` command writes, and a training plan.

## How it works

```
 you ──> ears.py ──> main.py ──> brain.py ──> main.py ──> voice.py ──> you
         speech       │  ▲       Claude Code,             text to
         to text      ▼  │       or a local model         speech
                     bank.py
                  searches my notes
```

- **`memory.md`** holds a few facts the assistant always knows.
- **`bank/`** holds everything it can look up. Each question pulls in only the few best matches.
- **`brain.py`** hides which AI model is in use, so switching from Claude Code to a local model is one line in `config.toml`.

## What was hard

**Giving it a lot of knowledge without slowing it down.** Sending every note with every question would be slow and use up my plan. Instead, `bank.py` cuts notes into chunks, indexes them with SQLite, and ranks them with BM25, a formula where rare words count for more. In a test with 2,000 made-up chats, a search took about 0.04 seconds. `show_search.py` prints the idea step by step.

**A bug with no error message.** The search skips chunks it has already shown the model. It tracked them by ID, but SQLite could reuse an ID after a file changed, so a newly logged lift sometimes looked like old news and was left out. Comparing the text itself fixed it.

**Keeping replies quick.** Starting Claude Code is slow, so the program starts it once and keeps it open. It also logs how long each reply takes. In my first six typed messages, the first word arrived in 0.4 to 1.0 seconds.

## Run it

You need an Apple Silicon Mac on macOS 14 or newer, Python 3.11 to 3.13, and [Claude Code](https://code.claude.com/docs) installed and signed in. Setup downloads a few GB.

```bash
git clone https://github.com/Jacobeshore/my-assistant.git
cd my-assistant
./setup.sh
./run.sh --text    # typing only
./run.sh           # typing and speech
```

Your notes stay out of Git. With Claude Code as the brain, your messages, `memory.md`, `personality.md` and the notes it looks up are sent to Anthropic. See the [guide](docs/GUIDE.md) for settings, privacy and using a local model.

## Status

**Working**
- Text chat with memory and note search
- Commands: `/note`, `/search`, `/remember`, `/lift`, `/gym`, `/today`
- Switching between a faster and a smarter model

**Built, still being tested**
- Speech in (Whisper) and speech out (Kokoro)
- Importing a Claude data export
- Running on a local model through Ollama

**Next**
- Search by meaning, so "leg workout" finds a note that only says "squats"
- Hands-free conversation
- Looking at the screen, only when asked

## How I built this

I'm a math and computer science student at UC San Diego, and I'm building this to learn. I set the goals and direction, and Claude wrote most of the first version with me. I added the `/lift`, `/gym` and `/today` commands myself, and I'm writing more of it as I go.
