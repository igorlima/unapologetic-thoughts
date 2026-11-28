#!/usr/bin/env python3
"""Script to convert PDF files to markdown and then to EPUB using Google Gemini API."""

# How I use Gemini on my PDF files using Python
"""
See requirements to set up a virtual environment and install the necessary packages:
- `./requirements/gemini-pdf2md.requirements.txt`
"""

import argparse
import os
import re
import subprocess

from lib.prompts import (
  KNOWLEDGE_EXTRACTION_PROMPT,
  MARKDOWN_ORGANIZATION_PROMPT,
  MARKDOWN_PLACEHOLDER,
  PDF_TO_MARKDOWN_PROMPT,
  RECENT_NEWS_PROMPT,
  SUMMARY_PROMPT,
)

DEFAULT_GENAI_MODEL = "gemini-3.5-flash-lite"

# Prompts that can be added as new chapters with `--add-chapter`.
CHAPTER_PROMPTS = {
  "summary": SUMMARY_PROMPT,
  "knowledge-graph": KNOWLEDGE_EXTRACTION_PROMPT,
  "recent-news": RECENT_NEWS_PROMPT,
}

def create_genai_client():
  # https://github.com/googleapis/python-genai
  # https://ai.google.dev/gemini-api/docs/libraries
  import ssl
  from google import genai
  from google.genai import types

  # google-genai 3.x uses httpx2, which builds its own truststore SSL context.
  # That recurses forever when pip-system-certs has already injected pip's
  # vendored truststore into `ssl`, so pass the default context explicitly.
  return genai.Client(
    http_options=types.HttpOptions(
      client_args={"verify": ssl.create_default_context()},
    ),
  )

def parse_chapter_spec(value):
  """Parse `PROMPT[:POSITION]` into (prompt name, 1-based position or None for the end)."""
  # POSITION is optional: without it the chapter is appended at the end, the same
  # as `:end`. So `-c summary knowledge-graph recent-news` appends the three
  # chapters at the end in that order. A position is only needed to place a
  # chapter elsewhere, and both styles can be mixed, e.g. `-c summary:1 recent-news`
  # puts the summary first and the news last.
  prompt_name, _, position = value.partition(":")
  if prompt_name not in CHAPTER_PROMPTS:
    raise argparse.ArgumentTypeError(
      f"unknown prompt '{prompt_name}' (choose from: {', '.join(CHAPTER_PROMPTS)})"
    )
  if position in ("", "end"):
    return prompt_name, None
  if not position.isdigit() or int(position) < 1:
    raise argparse.ArgumentTypeError(
      f"invalid position '{position}' in '{value}' (use a number starting at 1, or 'end')"
    )
  return prompt_name, int(position)

parser = argparse.ArgumentParser(
  description=("""
  A script to convert PDF files to markdown and then to EPUB using Google Gemini API.
  If the markdown file already exists, it will be reused to generate the EPUB.
  """
  ),
  epilog=("""
  Before running the script, make sure to set your Gemini API key in the environment variable:\n
  `export GEMINI_API_KEY="your_api_key_here"` or
  `export HF_TOKEN="your_huggingface_token_here"` (if using docling extraction method)
  """
  ),
)
parser.add_argument(
  "-i", "--input-file",
  type=str,
  required=False,
  help="The path to the input file."
)
parser.add_argument(
  "-f", "--force-ai-extraction",
  action=argparse.BooleanOptionalAction,
  default=False,
  help="Force AI extraction even if markdown file exists."
)
parser.add_argument(
  "-o", "--output",
  type=str,
  required=False,
  help="The output folder where the markdown and EPUB file will be saved."
)
parser.add_argument(
  "--copy-prompt",
  action="store_true",
  help="Copy the Markdown organization prompt to the clipboard and exit."
)
parser.add_argument(
  "-l", "--list-models",
  action="store_true",
  help=(
    "List the Google Gemini models available to your API key and exit. "
    "Models marked with * support content generation and can be used with --genai-model. "
    "Requires GEMINI_API_KEY."
  )
)
parser.add_argument(
  "-s", "--skip-env-check",
  action="store_true",
  help="Skip checking the environment variables required by the extraction method."
)
parser.add_argument(
  "-e", "--skip-epub",
  action="store_true",
  help="Only create the markdown file; skip the EPUB generation."
)
parser.add_argument(
  "-r", "--reorganize-markdown",
  action="store_true",
  help=(
    "Reorganize the markdown file with Google Gemini (using the Markdown "
    "organization prompt) and overwrite it. Requires GEMINI_API_KEY."
  )
)
parser.add_argument(
  "-c", "--add-chapter",
  action="extend",
  nargs="+",
  type=parse_chapter_spec,
  metavar="PROMPT[:POSITION]",
  help=(
    "Generate a new chapter with Google Gemini and add it to the markdown file. "
    f"PROMPT is one of: {', '.join(CHAPTER_PROMPTS)}. "
    "POSITION is optional: the 1-based chapter number to insert it at, or 'end'. "
    "Without a position the chapter is appended at the end (same as ':end'), so "
    "`-c summary knowledge-graph recent-news` appends all three in that order. "
    "Accepts several values and can be repeated; chapters are inserted in the order given, "
    "and both styles can be mixed, e.g. `-c summary:1 recent-news` puts the summary "
    "first and the news last. "
    "Chapters are separated by a line of 5 or more dashes. Requires GEMINI_API_KEY."
  )
)
parser.add_argument(
  "-m",
  "--extraction-method",
  choices=["genai", "docling", "pymupdf4llm"],
  default="genai",
  help=(
    "PDF text extraction backend to use when generating markdown. "
    "For docling, set HF_TOKEN in your environment before running. "
    "For pymupdf4llm, markdown is extracted locally without an API key. "
    "If docling model downloads fail due to a corrupted Hugging Face cache, "
    "clear it with: rm -rf ~/.cache/huggingface/hub ~/.cache/huggingface/xet"
  )
)
parser.add_argument(
  "-g", "--genai-model",
  default=DEFAULT_GENAI_MODEL,
  help=(
    "Google Gemini model used for every Gemini call: the genai extraction, "
    "--reorganize-markdown, and --add-chapter (default: %(default)s). "
    "Models: https://aistudio.google.com/docs/models"
  )
)
args = parser.parse_args()
GENAI_MODEL = args.genai_model

if args.copy_prompt:
  subprocess.run(
    ["pbcopy"],
    input=MARKDOWN_ORGANIZATION_PROMPT,
    text=True,
    check=True,
  )
  print("Markdown organization prompt copied to the clipboard.")
  raise SystemExit(0)

if args.list_models:
  if not args.skip_env_check and not os.environ.get("GEMINI_API_KEY"):
    print("ERROR: GEMINI_API_KEY is not set (required by --list-models).")
    print("Set it before running the script:")
    print('  export GEMINI_API_KEY="xxxxxxxxxxxxxxxxxxxx"')
    print("Or pass --skip-env-check to proceed without verifying it.")
    exit(1)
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
    marker = "*" if "generateContent" in (model.supported_actions or []) else " "
    rows.append((marker, model_id, model.display_name or "", f"{model.input_token_limit or '-'}", f"{model.output_token_limit or '-'}"))
  id_width = max([len(r[1]) for r in rows] + [len("MODEL")])
  name_width = max([len(r[2]) for r in rows] + [len("DISPLAY NAME")])
  print(f"  {'MODEL':<{id_width}}  {'DISPLAY NAME':<{name_width}}  {'INPUT TOKENS':>12}  {'OUTPUT TOKENS':>13}")
  for marker, model_id, display_name, input_limit, output_limit in rows:
    print(f"{marker} {model_id:<{id_width}}  {display_name:<{name_width}}  {input_limit:>12}  {output_limit:>13}")
  print(f"\n{len(rows)} models. * = supports content generation (usable with --genai-model). Current default: {DEFAULT_GENAI_MODEL}")
  raise SystemExit(0)

if not args.input_file:
  parser.error("the following arguments are required: -i/--input-file")
if not args.output:
  parser.error("the following arguments are required: -o/--output")

print(f"Input File: {args.input_file}")
print(f"Output Folder: {args.output}")
print(f"Extraction Method: {args.extraction_method}")
print(f"Gemini Model: {GENAI_MODEL}")


import pathlib
# import pudb; pu.db
# import pudb;

# retrieve and encode the PDF byte
PDF_FILEPATH = pathlib.Path(args.input_file)
if not PDF_FILEPATH.exists():
  print(f"ERROR: File not found: {PDF_FILEPATH}")
  exit(1)
if not PDF_FILEPATH.is_file():
  print(f"ERROR: Not a file: {PDF_FILEPATH}")
  exit(1)

FILENAME = PDF_FILEPATH.stem
FILEEXT = PDF_FILEPATH.suffix
OUTPUT_FOLDER_PATH = pathlib.Path(args.output)
MD_FILEPATH = OUTPUT_FOLDER_PATH / pathlib.Path(FILENAME + '.md')

if not OUTPUT_FOLDER_PATH.exists():
  OUTPUT_FOLDER_PATH.mkdir(parents=True, exist_ok=True)

CHAPTER_SEPARATOR = "\n\n-----\n\n"

def split_markdown_in_chapters(md_text):
  # to test Regex
  # - https://pythex.org/
  # - https://regex101.com/
  #
  # python regex split multiline
  # https://stackoverflow.com/questions/13871893/python-regex-split-multiline-inclusive-of-pattern
  #
  # split text into chapters
  chapters = re.split(r'^-{5,}$', md_text, flags=re.MULTILINE)
  # remove leading and trailing whitespaces
  chapters = [c.strip() for c in chapters]
  # remove empty chapter
  # https://sparkbyexamples.com/python/python-remove-empty-strings-from-list/
  chapters = [c for c in chapters if c]
  return chapters

NEEDS_EXTRACTION = args.force_ai_extraction or not MD_FILEPATH.exists()

REQUIRED_ENV_VARS = {
  "genai": "GEMINI_API_KEY",
  "docling": "HF_TOKEN",
}
required_env_vars = {}
if NEEDS_EXTRACTION and args.extraction_method in REQUIRED_ENV_VARS:
  required_env_vars[REQUIRED_ENV_VARS[args.extraction_method]] = f"the '{args.extraction_method}' extraction method"
if args.reorganize_markdown:
  required_env_vars.setdefault("GEMINI_API_KEY", "--reorganize-markdown")
if args.add_chapter:
  required_env_vars.setdefault("GEMINI_API_KEY", "--add-chapter")
if not args.skip_env_check:
  missing_env_vars = {name: reason for name, reason in required_env_vars.items() if not os.environ.get(name)}
  if missing_env_vars:
    for name, reason in missing_env_vars.items():
      print(f"ERROR: {name} is not set (required by {reason}).")
    print("Set it before running the script:")
    for name in missing_env_vars:
      print(f'  export {name}="xxxxxxxxxxxxxxxxxxxx"')
    print("Or pass --skip-env-check to proceed without verifying it.")
    exit(1)

if NEEDS_EXTRACTION:
  if args.extraction_method == "docling":
    os.environ["HF_HUB_DISABLE_XET"] = "1"

    from docling.document_converter import DocumentConverter

    converter = DocumentConverter()
    result = converter.convert(str(PDF_FILEPATH))
    MARKDOWN_TEXT = result.document.export_to_markdown()
  elif args.extraction_method == "pymupdf4llm":
    import pymupdf4llm

    MARKDOWN_TEXT = pymupdf4llm.to_markdown(str(PDF_FILEPATH))
  else:
    from google.genai import types

    client = create_genai_client()
    # https://ai.google.dev/gemini-api/docs/document-processing#python
    # https://aistudio.google.com/docs/models
    response = client.models.generate_content(
      # model="gemini-2.5-flash",
      model=GENAI_MODEL,
      contents=[
          types.Part.from_bytes(
            data=PDF_FILEPATH.read_bytes(),
            mime_type='application/pdf',
          ),
          PDF_TO_MARKDOWN_PROMPT])
    MARKDOWN_TEXT = response.text
  # print(MARKDOWN_TEXT)
  with open(MD_FILEPATH, 'w', encoding='utf-8') as file:
    file.write(MARKDOWN_TEXT)
  print(f"Markdown file saved to: {MD_FILEPATH}")
else:
  print(f"Reusing existing markdown file: {MD_FILEPATH}")
  with open(MD_FILEPATH, 'r', encoding='utf-8') as file:
    MARKDOWN_TEXT = file.read()

if args.reorganize_markdown:
  print(f"Reorganizing markdown with {GENAI_MODEL}...")
  try:
    client = create_genai_client()
    response = client.models.generate_content(
      model=GENAI_MODEL,
      contents=MARKDOWN_ORGANIZATION_PROMPT.replace(MARKDOWN_PLACEHOLDER, MARKDOWN_TEXT),
    )
    if not response.text:
      raise ValueError("Gemini returned an empty response")
    with open(MD_FILEPATH, 'w', encoding='utf-8') as file:
      file.write(response.text)
    MARKDOWN_TEXT = response.text
    print(f"Reorganized markdown file saved to: {MD_FILEPATH}")
  except Exception as ex:
    print(f"WARNING: could not reorganize the markdown ({type(ex).__name__}: {ex}).")
    print(f"Keeping the previous markdown file: {MD_FILEPATH}")

if args.add_chapter:
  from datetime import date

  client = None
  # every new chapter is generated from the document as it was before adding chapters
  source_markdown = MARKDOWN_TEXT
  chapters = split_markdown_in_chapters(MARKDOWN_TEXT)
  added_chapters = 0
  for prompt_name, position in args.add_chapter:
    print(f"Generating '{prompt_name}' chapter with {GENAI_MODEL}...")
    try:
      client = client or create_genai_client()
      prompt = CHAPTER_PROMPTS[prompt_name].replace(MARKDOWN_PLACEHOLDER, source_markdown)
      if prompt_name == "recent-news":
        # lets the model tell how old its knowledge is compared with today
        prompt = f"Today's date is {date.today().isoformat()}.\n{prompt}"
      response = client.models.generate_content(model=GENAI_MODEL, contents=prompt)
      if not response.text:
        raise ValueError("Gemini returned an empty response")
      # a dash line inside the chapter would split it into two chapters
      chapter_text = re.sub(r'^-{5,}$', '***', response.text.strip(), flags=re.MULTILINE)
    except Exception as ex:
      warning = f"WARNING: could not generate the '{prompt_name}' chapter ({type(ex).__name__}: {ex})."
      print(warning)
      # keep the warning in the document as the chapter content, so the failure is visible there too
      warning = re.sub(r'^-{5,}$', '***', warning, flags=re.MULTILINE)
      chapter_text = f"# Chapter '{prompt_name}' not generated\n\n```text\n{warning}\n```"
    index = len(chapters) if position is None else min(position, len(chapters) + 1) - 1
    chapters.insert(index, chapter_text)
    added_chapters += 1
    print(f"Added '{prompt_name}' as chapter {index + 1} of {len(chapters)}.")

  if added_chapters:
    new_markdown = CHAPTER_SEPARATOR.join(chapters) + "\n"
    try:
      with open(MD_FILEPATH, 'w', encoding='utf-8') as file:
        file.write(new_markdown)
      MARKDOWN_TEXT = new_markdown
      print(f"Markdown file with {added_chapters} new chapter(s) saved to: {MD_FILEPATH}")
    except Exception as ex:
      print(f"WARNING: could not save the new chapters ({type(ex).__name__}: {ex}).")
      print(f"Keeping the previous markdown file: {MD_FILEPATH}")

if args.skip_epub:
  print("Skipping EPUB generation.")
  raise SystemExit(0)


import markdown
import xml2epub

# https://github.com/Python-Markdown/markdown
# https://pypi.org/project/Markdown/
# https://python-markdown.github.io/reference/
# https://python-markdown.github.io/extensions/
# https://python-markdown.github.io/extensions/tables/
# https://python-markdown.github.io/changelog/#the-tables-extension-now-uses-a-style-attribute-instead-of-an-align-attribute-for-alignment
# https://python-markdown.github.io/reference/markdown/extensions/tables/#markdown.extensions.tables
def convert_markdown_to_html(html_text, extensions=[]):
  print("converting markdown to html...")
  output = markdown.markdown(html_text, extensions=extensions)
  print("converted md to html.")
  return output

def generate_epub(html_text='', title=None, output_directory=None, filename=None, chapters=None):
  # Basic Usage of xml2epub
  # https://pypi.org/project/xml2epub/#basic-usage
  book = xml2epub.Epub(title, creator="Igor Lima", publisher="Journaling, notes, and ideas...", toc_location="beginning")
  if chapters:
    for chapter_num, chapter_text in enumerate(chapters):
      chapter = xml2epub.create_chapter_from_string(chapter_text, title=f"Chapter {chapter_num+1}")
      book.add_chapter(chapter)
  else:
    chapter = xml2epub.create_chapter_from_string(html_text)
    book.add_chapter(chapter)
  book.create_epub(output_directory, filename)

generate_epub(
  chapters = [
    # Preserve common Markdown structures when converting chapters to EPUB:
    # - fenced_code: converts fenced code blocks (```...```) to <pre><code>.
    # - tables: converts pipe-delimited Markdown tables to HTML tables.
    # - codehilite: adds syntax highlighting classes to code blocks.
    # - nl2br: converts ordinary line breaks to HTML <br> elements.
    # - sane_lists: prevents unexpected list nesting and start-number changes.
    # References:
    # https://github.com/Python-Markdown/markdown
    # https://pypi.org/project/Markdown/
    # https://python-markdown.github.io/reference/
    # https://python-markdown.github.io/extensions/
    # https://python-markdown.github.io/extensions/tables/
    convert_markdown_to_html(
      chapter_text,
      extensions=['fenced_code', 'tables', 'codehilite', 'sane_lists'],
    )
      for chapter_text in split_markdown_in_chapters(MARKDOWN_TEXT)
  ],
  title = 'Code Sample',
  # output_directory = '/tmp/'
  output_directory = OUTPUT_FOLDER_PATH,
  filename = FILENAME,
)



"""
REFERENCE:
  How I use Gemini on my PDF files using Python
    https://medium.com/@woyera/how-i-use-gemini-on-my-pdf-files-using-python-50f4eaba4f0b
  Gemini API Documentation
    https://ai.google.dev/gemini-api/docs/
  Migrate to the Google GenAI SDK
    https://ai.google.dev/gemini-api/docs/migrate
  Convert a PDF to Markdown Online: everything happens right in your browser
    https://www.pdftomarkdown.co/
    https://pdf2md.morethan.io/
  Convert a Markdown file to EPUB:
    - https://workflowy.com/#/1f4d050fae3d
    $> brew install pandoc
    $> pandoc -s -r markdown index.md -o index.epub
    $> pandoc -s -r markdown index.md -o index.epub --metadata title="My Book Title" --metadata author="Author Name"
    # to specifically claim the README.md is in Github-Flavored Markdown:
    $> pandoc -s -r gfm README.md -o README.epub
    $> pandoc --from=gfm --to=epub -o README.md README.epub
  A terminal EPUB Book Reader
    https://github.com/bugzmanov/bookokrat
    https://terminaltrove.com/bookokrat/
     ┌─────────────────────────────────────────────────────────────────────────────┐
     │ GLOBAL COMMANDS                                                             │
     ├─────────────────────────────────────────────────────────────────────────────┤
     │ q        Quit application                                                   │
     │ Tab      Switch focus between library/TOC and content panels                │
     │ Esc      Clear selection/search or dismiss popups                           │
     │ Ctrl+z   Toggle zen mode (hide sidebar/status bar)                          │
     │ ?        Show help screen                                                   │
     │ Space+t  Open theme selector                                                │
     │ + / -    Increase/decrease content margins                                  │
     └─────────────────────────────────────────────────────────────────────────────┘
     ┌─────────────────────────────────────────────────────────────────────────────┐
     │ MY FAVORITE shortcuts                                                       │
     ├─────────────────────────────────────────────────────────────────────────────┤
     │ Ctrl+z   Toggle zen mode (hide sidebar/status bar)                          │
     │ Ctrl+d / Ctrl+u   Scroll half-page down/up                                  │
     │ n                     Toggle normal mode                                    │
     │                       (Vim motions, visual selection, yanking)              │
     │ v / V (normal mode)   Enter visual character/line selection;                │
     │                       y to yank, Esc to exit                                │
     └─────────────────────────────────────────────────────────────────────────────┘
     ┌─────────────────────────────────────────────────────────────────────────────┐
     │ NAVIGATION (Vim-style)                                                      │
     ├─────────────────────────────────────────────────────────────────────────────┤
     │ j/k               Move down/up (works in all lists and reader)              │
     │ h/l               Collapse/expand in TOC; previous/next chapter in reader   │
     │ Ctrl+d / Ctrl+u   Scroll half-page down/up                                  │
     │ Ctrl+f / Ctrl+b   Scroll full-page down/up                                  │
     │ gg                Jump to top                                               │
     │ G                 Jump to bottom                                            │
     │ Ctrl+o / Ctrl+i   Jump backward/forward in history                          │
     ├─────────────────────────────────────────────────────────────────────────────┤
     │ n                     Toggle normal mode                                    │
     │                       (Vim motions, visual selection, yanking)              │
     │ v / V (normal mode)   Enter visual character/line selection;                │
     │                       y to yank, Esc to exit                                │
     └─────────────────────────────────────────────────────────────────────────────┘
     ┌─────────────────────────────────────────────────────────────────────────────┐
     │ SEARCH                                                                      │
     ├─────────────────────────────────────────────────────────────────────────────┤
     │ /         Start search (filter in library/TOC; search in reader)            │
     │ n / N     Jump to next/previous match                                       │
     │ Space+f   Reopen last book-wide search                                      │
     │ Space+F   Start fresh book-wide search                                      │
     └─────────────────────────────────────────────────────────────────────────────┘
     ┌─────────────────────────────────────────────────────────────────────────────┐
     │ LIBRARY & TOC PANEL                                                         │
     ├─────────────────────────────────────────────────────────────────────────────┤
     │ Enter   Open highlighted book or heading                                    │
     │ h / l   Collapse/expand entry                                               │
     │ H / L   Collapse/expand all                                                 │
     └─────────────────────────────────────────────────────────────────────────────┘
     ┌─────────────────────────────────────────────────────────────────────────────┐
     │ READER PANEL (press n to enter/exit)                                        │
     ├─────────────────────────────────────────────────────────────────────────────┤
     │ h / l                 Previous/next chapter                                 │
     │ ........................................................................... │
     │ { / }                 Jump to previous / next paragraph                     │
     │ w/W/b/e               Word motions (small/Big)                              │      
     │ 0/^/$                 Line start / first non-space / end                    │
     │ Ctrl+d/u/f/b          Half / full page scroll                               │
     │ f/F/t/T ;             Find/till char and repeat                             │
     │ ........................................................................... │
     │ Space+s               Toggle raw HTML view                                  │
     │ Space+c               Copy entire chapter                                   │
     │ Space+z               Copy debug transcript                                 │
     │ c or Ctrl+C           Copy selection                                        │
     │ p                     Toggle profiler overlay                               │
     │ n                     Toggle normal mode                                    │
     │                       (Vim motions, visual selection, yanking)              │
     │ v / V (normal mode)   Enter visual character/line selection;                │
     │                       y to yank, Esc to exit                                │
     │ ........................................................................... │
     │ Esc                   Exit visual mode                                      │
     └─────────────────────────────────────────────────────────────────────────────┘
     ┌─────────────────────────────────────────────────────────────────────────────┐
     │ COMMENTS & ANNOTATIONS                                                      │
     ├─────────────────────────────────────────────────────────────────────────────┤
     │ a         Create or edit comment on selection                               │
     │ d         Delete comment under cursor                                       │
     │ Space+a   Open comments/annotations viewer                                  │
     │ dd        Delete highlighted comment (in comments viewer)                   │
     └─────────────────────────────────────────────────────────────────────────────┘
     ┌─────────────────────────────────────────────────────────────────────────────┐
     │ POPUPS & EXTERNAL ACTIONS                                                   │
     ├─────────────────────────────────────────────────────────────────────────────┤
     │ Space+h   Toggle reading history popup                                      │
     │ Space+d   Show book statistics popup                                        │
     │ Space+a   Open comments/annotations viewer                                  │
     │ Space+o   Open current book in OS viewer                                    │
     │ Enter     Open image popup (when on image) or activate popup selection      │
     └─────────────────────────────────────────────────────────────────────────────┘

  GITHUB CLI
     ┌─────────────────────────────────────────────────────────────────────────────┐
     │ LIST OF PRS INVOLVING ME                                                    │
     ├─────────────────────────────────────────────────────────────────────────────┤
     │ PAGER=less gh pr view 13992                                                 │
     │   view PR using a pager                                                     │
     │ gh search prs --state=open --involves=@me                                   │
     │   list of prs involving me                                                  │
     │ gh pr list -S "state:open type:pr in:name IPM"                              │
     │   search by PR title                                                        │
     │ gh pr list -S "is:open type:pr involves:@me"                                │
     │   looking for things related to me                                          │
     └─────────────────────────────────────────────────────────────────────────────┘
     ┌─────────────────────────────────────────────────────────────────────────────┐
     │ COMMANDS                                                                    │
     ├─────────────────────────────────────────────────────────────────────────────┤
     │ gh auth login                                                               │
     │ gh repo --help                                                              │
     │ gh pr view [<number> | <url> | <branch>] [flags]                            │
     │    -c, --comments   View pull request comments                              │
     │ gh pr list [flags]                                                          │
     │    https://cli.github.com/manual/gh_pr_list                                 │
     │    -a, --assignee <string>                                                  │
     │    -A, --author <string>                                                    │
     │    -L, --limit <int>                                                        │
     │    -S, --search <query>                                                     │
     │    -s, --state <string>                                                     │
     │      filter by state: {open|closed|merged|all}                              │
     └─────────────────────────────────────────────────────────────────────────────┘

  MARKDOWN VIEWER TERMINAL
     Terminal Markdown Viewer
     https://github.com/axiros/terminal_markdown_viewer
     $> mkdir -p ~/Downloads/terminal-reading/md
     $> vi ~/Downloads/terminal-reading/md/$(date +%Ya%mm%dd-%Hh%Mm%Ss).md
     ┌─────────────────────────────────────────────────────────────────────────────┐
     │ MDV CLI USAGE                                                               │
     ├─────────────────────────────────────────────────────────────────────────────┤
     │ pip install mdv                                                             │
     │ https://github.com/axiros/terminal_markdown_viewer                          │
     │                                                                             │
     │ mdv - << EOF                                                                │
     │ This is a longer text                                                       │
     │ that spans multiple lines.                                                  │
     │ It is being provided via a here-document.                                   │
     │ EOF                                                                         │
     │                                                                             │
     │ cat << EOF | mdv -                                                          │
     │ This is line one.                                                           │
     │ This is line two with a pattern.                                            │
     │ This is line three.                                                         │
     │ EOF                                                                         │
     └─────────────────────────────────────────────────────────────────────────────┘
     ┌────────────────────────────────────────────────────────────────────────────────────────┐
     │ GLOW                                                                                   │
     ├────────────────────────────────────────────────────────────────────────────────────────┤
     │ brew install glow                                                                      │
     │ https://github.com/charmbracelet/glow                                                  │
     │                                                                                        │
     │ glow README.md                                                                         │
     │ # to use pager                                                                         │
     │ glow -p README.md                                                                      │
     │ glow README.md -p                                                                      │
     │                                                                                        │
     │ glow 'http://wiki.ilima.xyz/index.md'                                                  │
     │ curl -X GET 'http://wiki.ilima.xyz/index.md' | glow -                                  │
     │ glow 'https://ilima-reading.s3.us-east-2.amazonaws.com/how-to-vim.md'                  │
     │ curl -X GET 'https://ilima-reading.s3.us-east-2.amazonaws.com/how-to-vim.md' | glow -  │
     │                                                                                        │
     │ glow - << EOF                                                                          │
     │ This is a longer text                                                                  │
     │ EOF                                                                                    │
     │                                                                                        │
     │ cat << EOF | glow -                                                                    │
     │ This is line one.                                                                      │
     │ EOF                                                                                    │
     └────────────────────────────────────────────────────────────────────────────────────────┘
     ┌────────────────────────────────────────────────────────────────────────────────────────┐
     │ LEAF                                                                                   │
     ├────────────────────────────────────────────────────────────────────────────────────────┤
     │ npm update -g @rivolink/leaf                                                           │
     │ https://github.com/rivolink/leaf                                                       │
     │ https://terminaltrove.com/leaf                                                         │
     │                                                                                        │
     │ leaf TESTING.md                          # Open a Markdown file                        │
     │ leaf --picker                            # Open the classic directory browser picker   │
     │ cat TESTING.md | leaf                    # Preview a local file through stdin          │
     │ leaf                                     # Open the fuzzy Markdown picker              │
     │ leaf --auto-complete                     # Enable Tab completion for all arguments     │
     │ fzf --preview 'leaf --inline ansi {}'    # Use as a fzf preview                        │
     │ fzf --preview 'leaf --inline ansi:$FZF_PREVIEW_COLUMNS {}' # Use as a fzf preview      │
     │                                                                                        │
     │ " Preview the current Markdown file in a vertical split using leaf                     │
     │ ```vim                                                                                 │
     │ nnoremap <Leader>md :vertical botright terminal leaf -w %<CR>                          │
     │ ```                                                                                    │
     │                                                                                        │
     │ Key Bindings (default)                                                                 │
     │ |-------------------|--------------------------------|                                 │
     │ | Key               | Action                         |                                 │
     │ |-------------------|--------------------------------|                                 │
     │ | j / ↓             | Scroll down                    |                                 │
     │ | k / ↑             | Scroll up                      |                                 │
     │ | d / PgDn          | Page down (20 lines)           |                                 │
     │ | u / PgUp          | Page up (20 lines)             |                                 │
     │ | g / Home          | Top                            |                                 │
     │ | G / End           | Bottom                         |                                 │
     │ | Ctrl+L            | Go to line                     |                                 │
     │ | Ctrl+F / /        | Find                           |                                 │
     │ | n / N             | Next / prev match              |                                 │
     │ | w                 | Toggle watch mode              |                                 │
     │ | r                 | Force reload (watch mode)      |                                 │
     │ | q                 | Quit                           |                                 │
     │ | ?                 | Show help popup                |                                 │
     │ | t                 | Toggle TOC sidebar             |                                 │
     │ | Shift+L           | Toggle line numbers            |                                 │
     │ | Shift+T           | Open theme picker              |                                 │
     │ | Shift+E           | Open editor picker             |                                 │
     │ | Shift+P           | Open file browser              |                                 │
     │ | Ctrl+P            | Open fuzzy picker              |                                 │
     │ | Ctrl+E            | Open in editor                 |                                 │
     │ | Ctrl+Click        | Open link                      |                                 │
     │ | Double-Click      | Copy link                      |                                 │
     │ | Shift+Drag        | Select text                    |                                 │
     │ | Option+Drag       | Select text (iTerm2)           |                                 │
     │ |-------------------|--------------------------------|                                 │
     │                                                                                        │
     └────────────────────────────────────────────────────────────────────────────────────────┘
     ┌────────────────────────────────────────────────────────────────────────────────────────┐
     │ TREEMD                                                                                 │
     ├────────────────────────────────────────────────────────────────────────────────────────┤
     │ brew install treemd                                                                    │
     │ https://github.com/epistates/treemd                                                    │
     │                                                                                        │
     │ treemd README.md        # Open specific file                                           │
     │ treemd .                # Open file picker in current directory                        │
     │ treemd docs/            # Open file picker in specified directory                      │
     │ treemd *.md             # Open file picker with matched files                          │
     │                                                                                        │
     │ Navigate cells with vim keys (hjkl), edit in-place, copy cells/rows/tables             │
     │                                                                                        │
     │ Other                                                                                  │
     │ - `e` edit the markdown file in-place (opens in $EDITOR)                               │
     │                                                                                        │
     │ Navigation                                                                             │
     │ - `j` / `k` or `↓` / `↑`: Move down/up                                                 │
     │ - `g` / `G` or `Home` / `End`: Jump to top/bottom                                      │
     │ - `p`: Jump to parent heading                                                          │
     │ - `d` / `u` or `PageDown` / `PageUp`: Page down/up                                     │
     │ - `Tab`: Switch focus (outline ↔ content)                                              │
     │ - `1`–`9`: Jump to heading number                                                      │
     │                                                                                        │
     │ Tree Operations                                                                        │
     │ - `Enter` / `Space`: Expand/collapse heading                                           │
     │ - `h` / `l` or `←` / `→`: Collapse/expand heading                                      │
     │ - `w`: Toggle outline visibility                                                       │
     │ - `[` / `]`: Adjust outline width                                                      │
     │                                                                                        │
     │ Search                                                                                 │
     │ - `s`: Search/filter headings                                                          │
     │ - `/`: Search document content                                                         │
     │ - `n` / `N`: Next/previous match                                                       │
     │ - `Esc`: Exit search mode                                                              │
     │                                                                                        │
     │ Links                                                                                  │
     │ - `f`: Enter link-follow mode                                                          │
     │ - `Tab` / `Shift+Tab`: Navigate links                                                  │
     │ - `1`–`9`: Jump to link by number                                                      │
     │ - `Enter`: Follow link                                                                 │
     │ - `b` / `Backspace`: Go back                                                           │
     │                                                                                        │
     │ Bookmarks & Help                                                                       │
     │ - `m`: Set bookmark                                                                    │
     │ - `'`: Jump to bookmark                                                                │
     │ - `?`: Show help overlay                                                               │
     │ - `q` / `Esc`: Quit                                                                    │
     │                                                                                        │
     └────────────────────────────────────────────────────────────────────────────────────────┘
     ┌────────────────────────────────────────────────────────────────────────────────────────┐
     │ HIKE                                                                                   │
     ├────────────────────────────────────────────────────────────────────────────────────────┤
     │ pip install hike                                                                       │
     │ https://github.com/davep/hike                                                          │
     │                                                                                        │
     │                                                                                        │
     └────────────────────────────────────────────────────────────────────────────────────────┘



  EPUB READING ONLINE
     Google Search "how to read epub online" for more options. Here are some online readers:
     • Google Play Books (https://play.google.com/books)
       - Upload the generated `.epub` file to your library, then open it in the browser.
       - The uploaded book can also be read from the Google Play Books mobile apps.
     • Flow - Online EPUB reader (https://flowoss.com/)
       - https://app.flowoss.com/
     • EPUB Reader (https://epub-reader.online/)
     • Free Online EPUB Reader | ePubReader.net (https://epubreader.net/)
     • Apple Books (https://books.apple.com/)



HOW TO RUN THIS SCRIPT:
export GEMINI_API_KEY="xxxxxxxxxxxxxxxxxxxx"
export HF_TOKEN="xxxxxxxxxxxxxxxxxxxx"
python3 gemini-pdf2md.py --help
python3 gemini-pdf2md.py --input-file="~/Downloads/terminal-reading/pdf/" --output="~/Downloads/terminal-reading/epub/"
python3 gemini-pdf2md.py --input-file ~/Downloads/terminal-reading/pdf/2026a01m05d.pdf --output ~/Downloads/terminal-reading/epub/
python3 gemini-pdf2md.py --input-file ~/Downloads/terminal-reading/pdf/test.pdf --output ~/Downloads/terminal-reading/md/ -m pymupdf4llm --skip-env-check --reorganize-markdown --force-ai-extraction --add-chapter summary --add-chapter knowledge-graph --add-chapter recent-news
python3 gemini-pdf2md.py -i ~/Downloads/terminal-reading/pdf/test.pdf -o ~/Downloads/terminal-reading/md/ -m pymupdf4llm -s -r -f -c summary -c knowledge-graph -c recent-news
python3 gemini-pdf2md.py --list-models
({
export GEMINI_API_KEY="xxxxxxxxxxxxxxxxxxxx"
export HF_TOKEN="xxxxxxxxxxxxxxxxxxxx"
python3 gemini-pdf2md.py --input-file="./data/vision-pdf-test.pdf" --output="./output/"
})

CONVERT MARKDOWN TO EPUB (standalone):
python3 md2epub.py --help
python3 md2epub.py --input-file ./notes.md --output ./output/
({
python3 md2epub.py -i ./notes.md -o ./output/
python3 md2epub.py --input-file="./data/sample.md" --output="./output/"
})

GENERATE AN API KEY
Follow these steps:
- In Google AI Studio, click Get API key in the left navigation panel.
  - https://aistudio.google.com/
- On the next page, click Create API key.
  - https://aistudio.google.com/apikey
- Select an existing Google Cloud project or create a new one. This project is used to manage billing for API usage.

# vi "$HOME/Library/Application Support/aichat/config.yaml"

OTHER scripts:
- batch converts PDFs in a folder `gemini-pdf2md.py`, saving outputs to a directory
  - `../cli-and-tui/scripts/reading.batch-convert-pdf2md2epub.sh`
- rename files in a folder to a consistent format with date and time
  - `../cli-and-tui/scripts/reading.rename-files.sh`
    - absolute path:
      - `~/workstation/github/unapologetic-thoughts/snippets/cli-and-tui/scripts/reading.rename-files.sh`
- to iterate over all PDFs in the current directory and uploads confirmed files to S3
  - `~/workstation/git-remote-s3/s3-code-sketch/bash/scripts/reading.upload_pdfs_to_s3_with_confirm.sh`
  - `~/workstation/git-remote-s3/s3-code-sketch/bash/scripts/reading.upload_markdowns_to_s3_with_confirm.sh`
- shortcuts:
  - `ctrl-w f` to open the script in Vim
  - `ctrl-w gf` to open the script in a new tab in Vim
  - `ctrl-w T` to open the script in a new tab in Vim
"""
