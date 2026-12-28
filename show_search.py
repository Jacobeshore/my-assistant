"""Watch a search happen, step by step.

    .venv/bin/python show_search.py
    .venv/bin/python show_search.py "how much should I squat"

This is a tiny version of what bank.py does. Change NOTES and run it again.
"""
import math
import re
import sys

NOTES = {
    "A": "the squat went well at the gym, the squat weight was 115",
    "B": "the gym was busy so the leg press was taken",
    "C": "the exam is on the first floor, the room is small",
    "D": "the song needs the saxophone in the intro",
}
SKIP = {"the", "was", "at", "is", "on", "so", "in", "my", "what", "how", "should", "i", "much"}


def words(text):
    return re.findall(r"\w+", text.lower())


question = " ".join(sys.argv[1:]) or "what was the squat weight at the gym"

print("STEP 1. The notes")
for name, text in NOTES.items():
    print(f"   {name}: {text}")

# The index flips things around: instead of note -> words, it's word -> notes.
index = {}
for name, text in NOTES.items():
    for word in words(text):
        index.setdefault(word, set()).add(name)

print("\nSTEP 2. The index: which notes contain each word (a few of them)")
for word in ("the", "gym", "squat", "saxophone"):
    print(f"   {word:<10} -> {', '.join(sorted(index.get(word, [])))}")


def rarity(word):
    """Few notes contain it -> big number. Every note contains it -> 0."""
    return math.log(len(NOTES) / len(index[word]))


print(f"\nSTEP 3. The question: {question}")
print("   How much is each word worth?  log(all notes / notes with the word)")
useful = []
for word in dict.fromkeys(words(question)):
    if word not in index:
        print(f"   {word:<10} not in any note")
    else:
        ignored = "   (in SKIP, ignored)" if word in SKIP else ""
        print(f"   {word:<10} log({len(NOTES)}/{len(index[word])}) = {rarity(word):.2f}{ignored}")
        if word not in SKIP:
            useful.append(word)

print("\nSTEP 4. Add up the worth of each matching word")
scores = {name: sum(rarity(w) for w in useful if w in words(text))
          for name, text in NOTES.items()}
for name, score in sorted(scores.items(), key=lambda pair: -pair[1]):
    print(f"   {name}: {score:.2f}  {'#' * round(score * 10)}")

print("\nThe real one, bm25, also gives credit for repeated words and is")
print("fairer to short notes, but this is the main idea.")
