#!/usr/bin/env python3
"""Script to convert PDF files to markdown and then to EPUB using Google Gemini API."""

# How I use Gemini on my PDF files using Python
"""
See requirements to set up a virtual environment and install the necessary packages:
- `./requirements/gemini-pdf2md.requirements.txt`
"""

import argparse
import os
import subprocess

MARKDOWN_ORGANIZATION_PROMPT = """
You are given a Markdown document that may have inconsistent formatting, unclear
structure, broken line wrapping, or poorly organized sections.

Rewrite the document into a clear, well-structured, readable Markdown document.
Preserve the complete content and the original meaning. Do not summarize,
shorten, omit, invent, or reinterpret any information.

Requirements:
- Keep every fact, detail, example, citation, code sample, table, list item,
  and important wording from the source.
- Fix line breaks that interrupt sentences and normalize unnecessary spacing.
- Identify headings and subheadings and apply an appropriate Markdown heading
  hierarchy.
- Format paragraphs, lists, numbered steps, blockquotes, links, emphasis,
  code blocks, and tables using valid Markdown syntax.
- Preserve the order and logical relationships of the original content unless
  a small rearrangement is necessary to make the existing structure clear.
- Do not add a title, summary, introduction, conclusion, or commentary that is
  not present in the source.
- Return only the revised Markdown document, with no explanation of the changes.
- Write in the same language as the source document.

Markdown document to organize:

<markdown>
PASTE THE MARKDOWN DOCUMENT HERE
</markdown>
"""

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
args = parser.parse_args()

if args.copy_prompt:
  subprocess.run(
    ["pbcopy"],
    input=MARKDOWN_ORGANIZATION_PROMPT,
    text=True,
    check=True,
  )
  print("Markdown organization prompt copied to the clipboard.")
  raise SystemExit(0)

if not args.input_file:
  parser.error("the following arguments are required: -i/--input-file")
if not args.output:
  parser.error("the following arguments are required: -o/--output")

print(f"Input File: {args.input_file}")
print(f"Output Folder: {args.output}")
print(f"Extraction Method: {args.extraction_method}")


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

if args.force_ai_extraction or not MD_FILEPATH.exists():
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
    # https://github.com/googleapis/python-genai
    # https://ai.google.dev/gemini-api/docs/libraries
    from google import genai
    from google.genai import types

    client = genai.Client()
    PROMPT = """
    You will be given PDF file that you need to process in three steps: extract it in markdown format, organize it for better readability, and provide a summary.

    Your task has three parts:

    **Part 1: Extract to Markdown Format**
    Convert the PDF content into clean markdown format. Ensure that:
    - Text formatting is preserved (bold, italics, etc.)
    - Any special characters or symbols are properly rendered
    - The content is presented exactly as it appears in the PDF, but in markdown syntax and **structure in a readable way**

    **Part 2: Organize the Content**
    Take the markdown content and reorganize it for improved readability:
    - Identify and properly separate distinct paragraphs or sections
    - Make headings and subheadings stand out using appropriate markdown heading levels (## for main headings, ### for subheadings, etc.)
    - Correct any obvious formatting issues such as:
      - Line breaks that occur in the middle of sentences
      - Inconsistent spacing between sections
      - Improperly formatted text
    - Format lists and bullet points properly using markdown list syntax (-, or numbered lists)
    - Clearly delineate tables or figures from the main text using appropriate markdown table syntax or code blocks
    - Ensure logical flow and visual hierarchy in the document structure

    **Part 3: Summarize the Content**
    Create a concise summary that captures the essence of the text:
    - Identify and state the main topic or theme
    - Highlight the key points or arguments presented
    - Note any important data, statistics, or examples that support the main ideas
    - Capture the overall conclusion or message
    - Keep your summary concise, aiming for approximately 10-15% of the original text length
    - Ensure the summary is coherent and can stand alone as a brief overview

    **Output Format:**
    Present your complete response using the following structure:

    # Markdown PDF Content
    [Write the extracted PDF content in markdown format here]

    # Organized Context
    [Write your organized and reformatted version here]

    # Summary
    [Write your concise summary here]

    **Important reminders:**
    - Maintain the original meaning and intent of the text throughout all three parts
    - Respond in the same language as the provided PDF content
    - Do not add information that wasn't in the original content
    - Focus on clarity and readability in your organization
    """
    # https://ai.google.dev/gemini-api/docs/document-processing#python
    response = client.models.generate_content(
      model="gemini-2.5-flash",
      contents=[
          types.Part.from_bytes(
            data=PDF_FILEPATH.read_bytes(),
            mime_type='application/pdf',
          ),
          PROMPT])
    MARKDOWN_TEXT = response.text
  # print(MARKDOWN_TEXT)
  with open(MD_FILEPATH, 'w', encoding='utf-8') as file:
    file.write(MARKDOWN_TEXT)
  print(f"Markdown file saved to: {MD_FILEPATH}")
else:
  print(f"Reusing existing markdown file: {MD_FILEPATH}")
  with open(MD_FILEPATH, 'r', encoding='utf-8') as file:
    MARKDOWN_TEXT = file.read()


import re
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
    convert_markdown_to_html(chapter_text, extensions=['fenced_code', 'tables'])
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
