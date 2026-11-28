"""Prompts used by `gemini-pdf2md.py`."""

# Placeholder replaced by the Markdown document in the prompts below.
MARKDOWN_PLACEHOLDER = "PASTE THE MARKDOWN DOCUMENT HERE"
# Block that ends each prompt below; the script replaces the placeholder with the document.
MARKDOWN_BLOCK = "\n<markdown>\n" + MARKDOWN_PLACEHOLDER + "\n</markdown>\n"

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
""" + MARKDOWN_BLOCK

PDF_TO_MARKDOWN_PROMPT = """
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

SUMMARY_PROMPT = """
You are given a Markdown document. Write a summary of it as a new chapter that
will be added to the same document.

Requirements:
- Start with the heading `# Summary`.
- Open with one or two sentences that state the main topic or theme.
- Follow with a "Key Points" list covering the main ideas, arguments, and
  conclusions, in the order they appear in the source.
- Include the important data, statistics, names, and examples that support
  the main ideas, exactly as they appear in the source.
- End with a short "Conclusion" paragraph with the overall message.
- Aim for approximately 10-15% of the source length.
- Use only information from the source. Do not add opinions or outside facts.
- Do not use horizontal rules (lines made of dashes).
- Return only the Markdown chapter, with no explanation.
- Write in the same language as the source document.

Markdown document to summarize:
""" + MARKDOWN_BLOCK

KNOWLEDGE_EXTRACTION_PROMPT = """
You are given a Markdown document. Restructure its knowledge so a reader can
understand and remember it more easily, especially where the source is dense.
The result will be added to the same document as a new chapter and read on an
e-reader such as a Kindle, so it must read well on a small, narrow screen.

Use these sections, in this order:
- Start with the heading `# Key Ideas Explained`.
- `## The Big Picture`: 3-5 plain sentences on what the document is about and
  why it matters.
- `## Key Concepts`: the 5-12 most important ideas, people, or terms. For each,
  one list item: the name in bold, then 1-2 short sentences explaining it in
  plain words, e.g. `- **Term**: what it is and why it matters.`
- `## How the Ideas Connect`: 4-10 list items, each one sentence linking two or
  more key concepts in plain words (what causes, depends on, is part of, or
  contrasts with what), e.g. `- **A** leads to **B** because ...`.
- `## Key Facts and Numbers`: a list of the important dates, numbers, and
  measurable claims, one per item, each with a few words of context.
  Leave this section out if the source has none.
- `## Step by Step`: a numbered list only if the source describes a process,
  method, or sequence of events. Leave this section out otherwise.
- `## Dense Parts Made Simple`: for the 2-5 hardest passages of the source, a
  short bold label for the passage, followed by a plain-language explanation
  of 2-4 sentences. Leave this section out if nothing is hard to follow.
- `## Quick Review`: 3-6 questions that test the main ideas, each followed by
  its short answer on the next line.

Writing style:
- Short sentences and short paragraphs; one idea per list item.
- Plain words; explain any jargon the first time it appears.
- Use only headings, paragraphs, bold text, and lists. Do not use tables,
  code blocks, diagrams, images, emojis, or nested lists deeper than one level.
- Use only information stated in the source. Do not add facts, opinions, or
  examples that are not supported by it.
- Do not use horizontal rules (lines made of dashes).
- Return only the Markdown chapter, with no explanation.
- Write in the same language as the source document.

Markdown document to restructure:
""" + MARKDOWN_BLOCK

RECENT_NEWS_PROMPT = """
You are given a Markdown document. From your own knowledge, write the most
recent news, data, and statistics you know about its main subject, as a new
chapter that will be added to the same document.

You do not have web access. Use only what you already know, and do not claim
to have searched or checked anything online.

Requirements:
- Start with the heading `# Recent News, Data and Statistics`.
- Right under the heading, add one italic line stating your knowledge cutoff:
  `_Based on the model's knowledge up to Month YYYY; not checked against live sources._`
- First identify the main subject and the 2-4 most important topics of the
  document, then give the most recent developments you know of for them.
- Prefer primary or reputable sources (official reports, research,
  established news outlets).
- `## Recent News`: a list of items, newest first. Each item has the date
  (YYYY-MM-DD, or YYYY-MM or YYYY if you don't know the exact day), a one or
  two sentence description, and the source by publisher and title:
  `- **YYYY-MM-DD**: Description. Source: Publisher, "Title"`
- `## Data and Statistics`: a list of items, one metric per item:
  `- **Metric**: value (date). Source: Publisher, "Title"`
- Add a Markdown link to a source only if you are confident the URL exists.
  Never make up a URL.
- `## How This Relates to the Document`: a short paragraph on whether this
  information confirms, updates, or contradicts the document.
- Every item must have a date and a named source. Leave out anything you
  cannot date or attribute, or that you are not sure about. Never invent
  dates, numbers, or sources.
- If you know nothing reliable on the subject, say so in one sentence instead
  of filling the sections.
- Do not use tables or horizontal rules (lines made of dashes).
- Return only the Markdown chapter, with no explanation.
- Write in the same language as the source document.

Markdown document to write about:
""" + MARKDOWN_BLOCK
