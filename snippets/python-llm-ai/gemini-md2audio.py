#!/usr/bin/env python3
"""Script to convert a Markdown file (or some of its chapters) to audio using the Google Gemini text-to-speech API."""

# How I listen to my Markdown files using Gemini text-to-speech
"""
See requirements to set up a virtual environment and install the necessary packages:
- `./requirements/gemini-md2audio.requirements.txt`
MP3 conversion requires `ffmpeg` in the PATH (`brew install ffmpeg`); without it a WAV file is kept.
"""

import argparse
import os
import re
import shutil
import subprocess
import time
import wave

DEFAULT_GENAI_MODEL = "gemini-3.8-flash-tts"
DEFAULT_VOICE = "Erinome"

# Gemini TTS returns WAV with 24 kHz, 16-bit, mono PCM (used as fallbacks when decoding)
PCM_RATE = 24000
PCM_SAMPLE_WIDTH = 2
PCM_CHANNELS = 1

# max characters sent to the TTS model in a single request
MAX_CHUNK_CHARS = 4000
MAX_ATTEMPTS = 3

# Prebuilt voices (there is no API endpoint to list them)
# https://ai.google.dev/gemini-api/docs/speech-generation#voices
VOICES = {
  "Zephyr": "Bright",
  "Puck": "Upbeat",
  "Charon": "Informative",
  "Kore": "Firm",
  "Fenrir": "Excitable",
  "Leda": "Youthful",
  "Orus": "Firm",
  "Aoede": "Breezy",
  "Callirrhoe": "Easy-going",
  "Autonoe": "Bright",
  "Enceladus": "Breathy",
  "Iapetus": "Clear",
  "Umbriel": "Easy-going",
  "Algieba": "Smooth",
  "Despina": "Smooth",
  "Erinome": "Clear",
  "Algenib": "Gravelly",
  "Rasalgethi": "Informative",
  "Laomedeia": "Upbeat",
  "Achernar": "Soft",
  "Alnilam": "Firm",
  "Schedar": "Even",
  "Gacrux": "Mature",
  "Pulcherrima": "Forward",
  "Achird": "Friendly",
  "Zubenelgenubi": "Casual",
  "Vindemiatrix": "Gentle",
  "Sadachbia": "Lively",
  "Sadaltager": "Knowledgeable",
  "Sulafat": "Warm",
}

# Other command-line tools that convert Markdown to text, shown by `--conversion-tools`.
# None of them is speech-ready on its own; `markdown_to_speech_text` is what this script uses.
CONVERSION_TOOLS = [
  {
    "name": "pandoc",
    "command": "pandoc -f gfm -t plain --wrap=none FILE.md",
    "install": "brew install pandoc  (Python wrapper: pip install pypandoc)",
    "description": "Universal document converter; its `plain` writer gives the cleanest text of the three.",
    "pros": [
      "Real Markdown parser (GFM): removes #, ** and link URLs reliably",
      "Handles nested lists, escapes and tricky links correctly",
      "Lua filters can drop or rewrite elements (e.g. code blocks, tables)",
    ],
    "cons": [
      "Keeps code blocks (indented) - they would be read aloud",
      "Tables are drawn as ASCII columns with --- separator lines",
      "Horizontal rules become long lines of dashes",
      "Not Python: an external program that must be installed",
    ],
  },
  {
    "name": "mdv",
    "command": "mdv -A FILE.md",
    "install": "pip install mdv",
    "description": "Terminal Markdown viewer (Python); -A strips the ANSI colors.",
    "pros": [
      "Python package, installs with pip",
      "Removes the Markdown syntax for headings and emphasis",
    ],
    "cons": [
      "Built for viewing, not for plain text: adds decorations",
      "Links get markers like ① plus a [1] URL footnote",
      "Rules become ◈───◈ lines; code blocks are framed with |",
      "Warns when it cannot detect the terminal width (pipes)",
    ],
  },
  {
    "name": "glow",
    "command": "glow -s notty FILE.md",
    "install": "brew install glow",
    "description": "Terminal Markdown renderer (Go); `notty` is its plain style.",
    "pros": [
      "Fast, nice for reading Markdown in the terminal",
    ],
    "cons": [
      "Barely converts: keeps #, ** and *emphasis* markers",
      "Inserts terminal hyperlink escape codes around links",
      "Pads lines to the terminal width; tables keep | and --- lines",
      "Not Python: an external program that must be installed",
    ],
  },
]

def create_genai_client():
  # https://github.com/googleapis/python-genai
  # https://ai.google.dev/gemini-api/docs/libraries
  import ssl
  from google import genai
  from google.genai import types

  # google-genai 3.x uses httpx2, which builds its own truststore SSL context.
  # That recurses forever when pip-system-certs has already injected pip's
  # vendored truststore into `ssl`, so pass the default context explicitly.
  # Speech generation (Interactions API) is documented against v1beta:
  # https://aistudio.google.com/docs/speech-generation
  return genai.Client(
    http_options=types.HttpOptions(
      api_version="v1beta",
      client_args={"verify": ssl.create_default_context()},
    ),
  )

def parse_voice(value):
  """Validate a voice name (case-insensitive) and return it with its canonical casing."""
  for name in VOICES:
    if name.lower() == value.lower():
      return name
  raise argparse.ArgumentTypeError(
    f"unknown voice '{value}' (see --list-voices)"
  )

parser = argparse.ArgumentParser(
  description=("""
  A script to convert a Markdown file to audio using the Google Gemini text-to-speech API.
  Chapters are split by horizontal rules (5 or more dashes on their own line), the same
  way `gemini-pdf2md.py` writes them. When the file has several chapters, you are asked
  which ones to convert; one audio file is written per chapter.
  """
  ),
  epilog=("""
  Before running the script, make sure to set your Gemini API key in the environment variable:\n
  `export GEMINI_API_KEY="your_api_key_here"`
  """
  ),
)
parser.add_argument(
  "-i", "--input-file",
  type=str,
  required=False,
  help="The path to the input markdown file."
)
parser.add_argument(
  "-o", "--output",
  type=str,
  required=False,
  help="The output folder where the audio files will be saved."
)
parser.add_argument(
  "-l", "--list-models",
  action="store_true",
  help=(
    "List the Google Gemini models available to your API key and exit. "
    "Models marked with * are text-to-speech models and can be used with --genai-model. "
    "Requires GEMINI_API_KEY."
  )
)
parser.add_argument(
  "--list-voices",
  action="store_true",
  help="List the prebuilt voices that can be used with --voice and exit."
)
parser.add_argument(
  "--conversion-tools",
  action="store_true",
  help=(
    "List other command-line tools that convert Markdown to text (pandoc, mdv, glow), "
    "with their pros and cons for speech, and exit."
  )
)
parser.add_argument(
  "-s", "--skip-env-check",
  action="store_true",
  help="Skip checking that GEMINI_API_KEY is set."
)
parser.add_argument(
  "-g", "--genai-model",
  default=DEFAULT_GENAI_MODEL,
  help=(
    "Google Gemini text-to-speech model (default: %(default)s). "
    "Use gemini-3.8-flash-lite-tts for a faster, cheaper option. "
    "Models: https://ai.google.dev/gemini-api/docs/models"
  )
)
parser.add_argument(
  "-v", "--voice",
  type=parse_voice,
  default=DEFAULT_VOICE,
  help="Prebuilt voice used to read the text (default: %(default)s). See --list-voices."
)
args = parser.parse_args()
GENAI_MODEL = args.genai_model
VOICE = args.voice

if args.conversion_tools:
  print("Command-line tools to convert Markdown to text, and how well they suit speech.")
  print("This script uses its own `markdown_to_speech_text`: it skips code blocks, reads table rows")
  print("as lists, pauses after headings and drops link URLs - none of the tools below does all of that.")
  for tool in CONVERSION_TOOLS:
    path = shutil.which(tool["name"])
    print(f"\n{tool['name']}  ({'installed: ' + path if path else 'not installed'})")
    print(f"  {tool['description']}")
    print(f"  Usage:   {tool['command']}")
    print(f"  Install: {tool['install']}")
    print("  Pros:")
    for pro in tool["pros"]:
      print(f"    + {pro}")
    print("  Cons for speech:")
    for con in tool["cons"]:
      print(f"    - {con}")
  print("\nBest of the three: pandoc, plus a step that removes code blocks and tables.")
  raise SystemExit(0)

if args.list_voices:
  name_width = max(len(name) for name in VOICES)
  print(f"  {'VOICE':<{name_width}}  STYLE")
  for name, style in VOICES.items():
    marker = "*" if name == DEFAULT_VOICE else " "
    print(f"{marker} {name:<{name_width}}  {style}")
  print(f"\n{len(VOICES)} voices. * = default. Listen to samples at https://aistudio.google.com/generate-speech")
  raise SystemExit(0)

def check_api_key(reason):
  if args.skip_env_check or os.environ.get("GEMINI_API_KEY"):
    return
  print(f"ERROR: GEMINI_API_KEY is not set (required by {reason}).")
  print("Set it before running the script:")
  print('  export GEMINI_API_KEY="xxxxxxxxxxxxxxxxxxxx"')
  print("Or pass --skip-env-check to proceed without verifying it.")
  exit(1)

if args.list_models:
  check_api_key("--list-models")
  try:
    # keep the client in a variable: the list is fetched lazily, and a client
    # that is garbage collected closes its connection before the request is sent
    client = create_genai_client()
    models = list(client.models.list())
  except Exception as ex:
    print(f"ERROR: could not list the models ({type(ex).__name__}: {ex}).")
    exit(1)
  rows = []
  for model in sorted(models, key=lambda m: m.name or ""):
    model_id = (model.name or "").removeprefix("models/")
    marker = "*" if "tts" in model_id.lower() else " "
    rows.append((marker, model_id, model.display_name or "", f"{model.input_token_limit or '-'}", f"{model.output_token_limit or '-'}"))
  id_width = max([len(r[1]) for r in rows] + [len("MODEL")])
  name_width = max([len(r[2]) for r in rows] + [len("DISPLAY NAME")])
  print(f"  {'MODEL':<{id_width}}  {'DISPLAY NAME':<{name_width}}  {'INPUT TOKENS':>12}  {'OUTPUT TOKENS':>13}")
  for marker, model_id, display_name, input_limit, output_limit in rows:
    print(f"{marker} {model_id:<{id_width}}  {display_name:<{name_width}}  {input_limit:>12}  {output_limit:>13}")
  print(f"\n{len(rows)} models. * = text-to-speech (usable with --genai-model). Current default: {DEFAULT_GENAI_MODEL}")
  raise SystemExit(0)

if not args.input_file:
  parser.error("the following arguments are required: -i/--input-file")
if not args.output:
  parser.error("the following arguments are required: -o/--output")

print(f"Input File: {args.input_file}")
print(f"Output Folder: {args.output}")
print(f"Gemini Model: {GENAI_MODEL}")
print(f"Voice: {VOICE}")

check_api_key("the text-to-speech generation")


import pathlib

MD_FILEPATH = pathlib.Path(args.input_file).expanduser()
if not MD_FILEPATH.exists():
  print(f"ERROR: File not found: {MD_FILEPATH}")
  exit(1)
if not MD_FILEPATH.is_file():
  print(f"ERROR: Not a file: {MD_FILEPATH}")
  exit(1)

FILENAME = MD_FILEPATH.stem
OUTPUT_FOLDER_PATH = pathlib.Path(args.output).expanduser()

with open(MD_FILEPATH, 'r', encoding='utf-8') as file:
  MARKDOWN_TEXT = file.read()

def split_markdown_in_chapters(md_text):
  # same rule as `gemini-pdf2md.py`: chapters are separated by a line of 5 or more dashes
  # - https://pythex.org/
  # - https://regex101.com/
  chapters = re.split(r'^-{5,}$', md_text, flags=re.MULTILINE)
  chapters = [c.strip() for c in chapters]
  chapters = [c for c in chapters if c]
  return chapters

def markdown_to_speech_text(md_text):
  """Remove Markdown syntax so the TTS model reads plain prose."""
  text = md_text
  # fenced code blocks are not meant to be read aloud
  text = re.sub(r'^(```|~~~).*?^\1[^\n]*$', '', text, flags=re.MULTILINE | re.DOTALL)
  # HTML comments and tags
  text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)
  text = re.sub(r'<[^>\n]+>', '', text)
  # images and links: keep the alt / link text
  text = re.sub(r'!\[([^\]]*)\]\([^)]*\)', r'\1', text)
  text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
  text = re.sub(r'\[([^\]]+)\]\[[^\]]*\]', r'\1', text)
  # reference-style link definitions
  text = re.sub(r'^[ \t]*\[[^\]]+\]:[ \t]*\S+.*$', '', text, flags=re.MULTILINE)
  # table separator rows (|---|:---:|) and table pipes
  text = re.sub(r'^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*(\|[ \t]*:?-{3,}:?[ \t]*)*\|?[ \t]*$', '', text, flags=re.MULTILINE)
  text = re.sub(r'^[ \t]*\|(.*)\|[ \t]*$', lambda m: ', '.join(c.strip() for c in m.group(1).split('|') if c.strip()) + '.', text, flags=re.MULTILINE)
  # horizontal rules inside a chapter (***, ___, ---)
  text = re.sub(r'^[ \t]*([*_-])([ \t]*\1){2,}[ \t]*$', '', text, flags=re.MULTILINE)
  # headings: drop the hashes and end the line with a pause
  text = re.sub(r'^[ \t]{0,3}#{1,6}[ \t]+(.*?)[ \t]*#*[ \t]*$', lambda m: m.group(1) if m.group(1)[-1:] in '.!?:' else m.group(1) + '.', text, flags=re.MULTILINE)
  # blockquotes and list markers
  text = re.sub(r'^[ \t]*>+[ \t]?', '', text, flags=re.MULTILINE)
  text = re.sub(r'^[ \t]*([-*+]|\d+[.)])[ \t]+(\[[ xX]\][ \t]+)?', '', text, flags=re.MULTILINE)
  # emphasis, strikethrough and inline code
  text = re.sub(r'(\*\*|__)(.+?)\1', r'\2', text)
  text = re.sub(r'(?<![\w*])\*(?![ \t])(.+?)(?<![ \t])\*(?!\w)', r'\1', text)
  text = re.sub(r'(?<!\w)_(?![ \t])(.+?)(?<![ \t])_(?!\w)', r'\1', text)
  text = re.sub(r'~~(.+?)~~', r'\1', text)
  text = re.sub(r'`([^`]*)`', r'\1', text)
  # tidy up whitespace
  text = re.sub(r'[ \t]+', ' ', text)
  text = re.sub(r' *\n *', '\n', text)
  text = re.sub(r'\n{3,}', '\n\n', text)
  return text.strip()

def split_text_in_chunks(text, max_chars=MAX_CHUNK_CHARS):
  """Split text on paragraph (then sentence) boundaries into chunks of at most `max_chars`."""
  pieces = []
  for paragraph in re.split(r'\n\s*\n', text):
    paragraph = paragraph.strip()
    if not paragraph:
      continue
    if len(paragraph) <= max_chars:
      pieces.append(paragraph)
      continue
    # paragraph too long: split on sentence ends, and hard-split anything still too long
    for sentence in re.split(r'(?<=[.!?])\s+', paragraph):
      while len(sentence) > max_chars:
        cut = sentence.rfind(' ', 0, max_chars)
        cut = cut if cut > 0 else max_chars
        pieces.append(sentence[:cut])
        sentence = sentence[cut:].strip()
      if sentence:
        pieces.append(sentence)
  chunks = []
  current = ""
  for piece in pieces:
    joiner = "\n\n" if current else ""
    if len(current) + len(joiner) + len(piece) > max_chars:
      chunks.append(current)
      current = piece
    else:
      current += joiner + piece
  if current:
    chunks.append(current)
  return chunks

def chapter_title(chapter_text, width=60):
  match = re.search(r'^[ \t]{0,3}#{1,6}[ \t]+(.+?)[ \t]*#*[ \t]*$', chapter_text, flags=re.MULTILINE)
  title = match.group(1) if match else chapter_text.strip().splitlines()[0]
  title = markdown_to_speech_text(title) or title
  return title if len(title) <= width else title[:width - 3] + "..."

def parse_chapter_selection(value, total):
  """Parse `1,3,5-7` or `all` into a sorted list of 1-based chapter numbers."""
  value = value.strip().lower()
  if value in ("all", "a", "*"):
    return list(range(1, total + 1))
  selected = set()
  for part in value.replace(" ", ",").split(","):
    if not part:
      continue
    start, sep, end = part.partition("-")
    if not start.isdigit() or (sep and not end.isdigit()):
      raise ValueError(f"invalid value '{part}'")
    start, end = int(start), int(end) if sep else int(start)
    if start > end:
      start, end = end, start
    if start < 1 or end > total:
      raise ValueError(f"'{part}' is out of range (chapters go from 1 to {total})")
    selected.update(range(start, end + 1))
  if not selected:
    raise ValueError("no chapter selected")
  return sorted(selected)

def ask_chapters(chapters):
  print(f"\nThe markdown file has {len(chapters)} chapters:")
  number_width = len(str(len(chapters)))
  for number, chapter_text in enumerate(chapters, start=1):
    words = len(markdown_to_speech_text(chapter_text).split())
    print(f"  {number:>{number_width}}. {chapter_title(chapter_text)}  ({words} words)")
  while True:
    try:
      answer = input("\nChapters to convert (e.g. 1,3,5-7 or 'all'; empty to quit): ")
    except (EOFError, KeyboardInterrupt):
      print("\nNo chapter selected. Bye.")
      raise SystemExit(0)
    if not answer.strip():
      print("No chapter selected. Bye.")
      raise SystemExit(0)
    try:
      return parse_chapter_selection(answer, len(chapters))
    except ValueError as ex:
      print(f"Invalid selection: {ex}. Try again.")

# Set up the wave file to save the output
def wave_file(filename, pcm, channels=PCM_CHANNELS, rate=PCM_RATE, sample_width=PCM_SAMPLE_WIDTH):
  with wave.open(str(filename), "wb") as wf:
    wf.setnchannels(channels)
    wf.setsampwidth(sample_width)
    wf.setframerate(rate)
    wf.writeframes(pcm)

def decode_audio(audio):
  """Turn the Interactions API audio output into (pcm bytes, sample rate, channels)."""
  import base64
  import io

  data = audio.data
  if isinstance(data, str):
    data = base64.b64decode(data)
  if not data:
    raise ValueError("Gemini returned no audio")
  mime_type = (audio.mime_type or "").lower()
  if "wav" in mime_type or data[:4] == b"RIFF":
    with wave.open(io.BytesIO(data), "rb") as wf:
      if wf.getsampwidth() != PCM_SAMPLE_WIDTH:
        raise ValueError(f"unexpected WAV sample width {wf.getsampwidth()}")
      return wf.readframes(wf.getnframes()), wf.getframerate(), wf.getnchannels()
  if "l16" in mime_type or "pcm" in mime_type:
    # e.g. `audio/l16;codec=pcm;rate=24000`
    rate = re.search(r'rate=(\d+)', mime_type)
    rate = int(rate.group(1)) if rate else (audio.sample_rate or PCM_RATE)
    return data, rate, audio.channels or PCM_CHANNELS
  raise ValueError(f"unsupported audio format '{audio.mime_type}'")

def is_retryable(ex):
  # client errors (bad request, auth, unknown model...) fail the same way every time
  code = getattr(ex, "code", None) or getattr(ex, "status_code", None)
  return not (isinstance(code, int) and 400 <= code < 500 and code != 429)

def text_to_pcm(client, text):
  """Generate speech for `text`. Returns (pcm bytes, sample rate, channels)."""
  # Speech generation (Text-to-speech) goes through the Interactions API;
  # `models.generate_content` now rejects `speech_config` for the TTS models.
  # https://ai.google.dev/gemini-api/docs/speech-generation
  for attempt in range(1, MAX_ATTEMPTS + 1):
    try:
      interaction = client.interactions.create(
        model=GENAI_MODEL,
        input=text,
        # `response_modalities` is only accepted by v1beta; `response_format` is the v1 way to ask for audio.
        # WAV is self-describing (rate, channels), so `decode_audio` never has to guess the PCM format.
        response_format={"type": "audio", "mime_type": "audio/wav"},
        generation_config={"speech_config": [{"voice": VOICE}]},
      )
      if not interaction.output_audio:
        errors = "; ".join(str(e) for e in (interaction.errors or []))
        raise ValueError(f"Gemini returned no audio (status: {interaction.status}{'; ' + errors if errors else ''})")
      return decode_audio(interaction.output_audio)
    except Exception as ex:
      if attempt == MAX_ATTEMPTS or not is_retryable(ex):
        raise
      wait = 5 * attempt
      print(f"    attempt {attempt} failed ({type(ex).__name__}: {ex}); retrying in {wait}s...")
      time.sleep(wait)

def save_audio(pcm, basepath, rate=PCM_RATE, channels=PCM_CHANNELS):
  """Save the PCM as WAV and convert it to MP3 when ffmpeg is available. Returns the final path."""
  wav_path = basepath.with_name(basepath.name + ".wav")
  wave_file(wav_path, pcm, channels=channels, rate=rate)
  ffmpeg = shutil.which("ffmpeg")
  if not ffmpeg:
    print("  WARNING: ffmpeg not found in the PATH; keeping the WAV file (brew install ffmpeg).")
    return wav_path
  mp3_path = basepath.with_name(basepath.name + ".mp3")
  result = subprocess.run(
    [ffmpeg, "-y", "-loglevel", "error", "-i", str(wav_path), "-codec:a", "libmp3lame", "-q:a", "2", str(mp3_path)],
    capture_output=True,
    text=True,
  )
  if result.returncode != 0:
    print(f"  WARNING: ffmpeg could not convert to MP3; keeping the WAV file.\n{result.stderr.strip()}")
    return wav_path
  wav_path.unlink()
  return mp3_path

CHAPTERS = split_markdown_in_chapters(MARKDOWN_TEXT)
if not CHAPTERS:
  print(f"ERROR: The markdown file is empty: {MD_FILEPATH}")
  exit(1)

if len(CHAPTERS) == 1:
  SELECTED = [1]
  print("\nThe markdown file has a single chapter; converting it.")
else:
  SELECTED = ask_chapters(CHAPTERS)

print(f"\nConverting chapter(s): {', '.join(map(str, SELECTED))}")
OUTPUT_FOLDER_PATH.mkdir(parents=True, exist_ok=True)

try:
  client = create_genai_client()
except Exception as ex:
  print(f"ERROR: could not create the Gemini client ({type(ex).__name__}: {ex}).")
  exit(1)
number_width = max(2, len(str(len(CHAPTERS))))
written = []
failed = []
for number in SELECTED:
  speech_text = markdown_to_speech_text(CHAPTERS[number - 1])
  if not speech_text:
    print(f"\nChapter {number}: no readable text; skipping.")
    failed.append(number)
    continue
  chunks = split_text_in_chunks(speech_text)
  print(f"\nChapter {number}: {chapter_title(CHAPTERS[number - 1])} ({len(speech_text.split())} words, {len(chunks)} chunk(s))")
  try:
    pcm = b""
    audio_format = None
    for chunk_number, chunk in enumerate(chunks, start=1):
      print(f"  chapter {number}: chunk {chunk_number}/{len(chunks)}...")
      chunk_pcm, rate, channels = text_to_pcm(client, chunk)
      # chunks are concatenated, so they must share the same format
      if audio_format and audio_format != (rate, channels):
        raise ValueError(f"chunk {chunk_number} audio format {(rate, channels)} differs from {audio_format}")
      audio_format = (rate, channels)
      pcm += chunk_pcm
    rate, channels = audio_format
    basepath = OUTPUT_FOLDER_PATH / f"{FILENAME}.chapter-{number:0{number_width}d}"
    audio_path = save_audio(pcm, basepath, rate=rate, channels=channels)
    seconds = len(pcm) / (rate * PCM_SAMPLE_WIDTH * channels)
    print(f"  Saved {audio_path} ({int(seconds // 60)}m{int(seconds % 60):02d}s)")
    written.append(audio_path)
  except Exception as ex:
    print(f"  WARNING: could not generate the audio for chapter {number} ({type(ex).__name__}: {ex}).")
    failed.append(number)

print(f"\nDone: {len(written)} audio file(s) written.")
for path in written:
  print(f"  {path}")
if failed:
  print(f"Failed chapter(s): {', '.join(map(str, failed))}")
if not written:
  exit(1)



"""
REFERENCE:
  Speech generation (Text-to-speech)
    https://ai.google.dev/gemini-api/docs/speech-generation
  Voices (listen to samples in AI Studio)
    https://ai.google.dev/gemini-api/docs/speech-generation#voices
    https://aistudio.google.com/generate-speech
  Gemini models
    https://ai.google.dev/gemini-api/docs/models
  Old reference script
    ~/workstation/gists/ivim-world/custom-vim/speech-gemini.py

HOW TO RUN THIS SCRIPT:
export GEMINI_API_KEY="xxxxxxxxxxxxxxxxxxxx"
python3 gemini-md2audio.py --help
python3 gemini-md2audio.py --list-voices
python3 gemini-md2audio.py --conversion-tools
python3 gemini-md2audio.py --list-models
python3 gemini-md2audio.py --input-file ~/Downloads/terminal-reading/md/test.md --output ~/Downloads/terminal-reading/audio/
python3 gemini-md2audio.py -i ~/Downloads/terminal-reading/md/test.md -o ~/Downloads/terminal-reading/audio/ -v Sadachbia
python3 gemini-md2audio.py -i ./notes.md -o ./output/ -g gemini-2.5-pro-preview-tts
# faster, cheaper TTS model
python3 gemini-md2audio.py -i ./notes.md -o ./output/ -g gemini-3.8-flash-lite-tts
# select the chapters non-interactively
echo "1,3" | python3 gemini-md2audio.py -i ./notes.md -o ./output/

ffplay ./output/notes.chapter-01.mp3

# SCRIPT TO CHANGE AUDIO SPEED
# the speed 0.7 makes slower the audio
# the speed 1.5 makes faster the audio
{
SPEED="0.9"
for file in *.chapter-*.mp3; do
  echo "$file"
  ffmpeg -i "$file" -af atempo=${SPEED} "speed-$SPEED.$file"
done
}

OTHER scripts:
- PDF to markdown (via Gemini) and then to EPUB
  - `./gemini-pdf2md.py`
- Markdown to EPUB
  - `./md2epub.py`
"""
