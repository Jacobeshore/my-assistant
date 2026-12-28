# My assistant, version 1

    you -> ears.py -> main.py -> brain.py -> main.py -> voice.py -> you

## Start it
Needs an Apple Silicon Mac on macOS 14 or newer, Python 3.11 to 3.13, and Claude Code installed and signed in.

    ./setup.sh        # once. Downloads a few GB of packages and the voice model
    ./run.sh --text   # test the brain first, no audio
    ./run.sh          # talk or type

The first time you talk, it downloads the listening model, and your Mac asks
to let Terminal use the microphone.

## The files
| File | What it does | Try changing |
|---|---|---|
| personality.md | How it acts | The humor number |
| config.toml | Voice, accent, speed, models | The voice blend |
| memory.md | What it always knows | Add a line |
| bank.py | Searches the bank | CHUNK_SIZE, or the SKIP words |
| import_claude.py | Turns a Claude export into bank files | |
| main.py | The loop connecting everything | Add a / command |
| brain.py | Claude Code or a local model | Add your own brain |
| voice.py | Text to speech | How sentences are split |
| ears.py | Speech to text | Stop recording on silence |

## Make it faster
Every reply adds a line to timings.csv:
- hearing_s: turning your speech into text
- first_word_s: waiting for the brain
- first_sound_s: total wait until it speaks

Find the biggest number, change one thing, and compare the averages.

## Use a local brain
Install Ollama, run `ollama pull qwen3.5:4b`, and set `brain = "ollama"` in
config.toml. For your own server later, change `ollama_url`.
A local brain can't search the web yet.

## The bank
memory.md is what it always knows. bank/ is what it can look up.
Put any .md or .txt file in bank/ and restart. To remove something, delete its file.

To import your Claude chats:
1. On claude.ai, go to Settings > Privacy > Export data.
2. Put every ZIP it gives you into exports/.
3. Run `.venv/bin/python import_claude.py`

bank.db is only the search index. If it ever acts odd, delete it and restart.

## What leaves your Mac
Only the few notes looked up for a message are sent, not the whole bank.
Your audio stays on your Mac. With the Claude Code brain, the text of your
messages, personality.md and memory.md go to Anthropic. Keep passwords and card
numbers out of memory.md. With a local brain, that text stays with you.
