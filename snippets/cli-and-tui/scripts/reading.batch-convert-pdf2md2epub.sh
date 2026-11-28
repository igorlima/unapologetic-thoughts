#!/bin/bash
set -euo pipefail

# The script processes all PDF files in a specified folder by converting each
# to markdown format using the `gemini-pdf2md.py` script and saves the results
# in an output directory.

PDF_DIR=~/Downloads/terminal-reading/pdf
OUTPUT_DIR=~/Downloads/terminal-reading/epub

# Show the folders before asking anything, so the user knows what will be processed
pdf_count=$(find "$PDF_DIR" -maxdepth 1 -name '*.pdf' 2>/dev/null | wc -l | tr -d ' ')
echo "Reading PDF files from: $PDF_DIR ($pdf_count PDF files found)"
echo "Saving the output to:   $OUTPUT_DIR"
echo

# Prompt the user for the delay between processing files
read -p "Enter the delay (in seconds) between processing each file (default: 1 second): " delay
# Set default delay to 1 second if no input is provided
delay=${delay:-1}

# Prompt the user for the extraction method used by gemini-pdf2md.py
read -p "Enter the extraction method (genai/docling/pymupdf4llm, default: genai): " extraction_method
# Set default extraction method to genai if no input is provided
extraction_method=${extraction_method:-genai}
case "$extraction_method" in
  genai|docling|pymupdf4llm) ;;
  *) echo "ERROR: unknown extraction method '$extraction_method' (choose genai, docling or pymupdf4llm)."; exit 1 ;;
esac

# Extra options passed to gemini-pdf2md.py, filled by the prompts below
extra_args=()

# Prompt the user whether to reorganize the extracted markdown with Gemini
read -p "Reorganize the extracted markdown with Gemini? (yes/no, default: no): " reorganize
case "$(echo "${reorganize:-no}" | tr '[:upper:]' '[:lower:]')" in
  y|yes) extra_args+=(--reorganize-markdown) ;;
  n|no) ;;
  *) echo "ERROR: please answer yes or no (got '$reorganize')."; exit 1 ;;
esac

# Prompt the user for new chapters to add (optional)
# Keep this list in sync with CHAPTER_PROMPTS in gemini-pdf2md.py
CHAPTER_PROMPTS=(summary knowledge-graph recent-news)
echo "Available chapters to add:"
echo "  - summary          summary of the document"
echo "  - knowledge-graph  key ideas explained for easier reading"
echo "  - recent-news      recent news, data and statistics (from the model's knowledge)"
echo "Use PROMPT[:POSITION] separated by spaces; without a position the chapter goes at the end."
echo "  e.g. summary:1 knowledge-graph recent-news"
read -p "Enter the chapters to add (default: none): " -a chapters
if [ ${#chapters[@]} -gt 0 ]; then
  # validate up front, so a typo doesn't stop the batch at the first file
  for chapter in "${chapters[@]}"; do
    prompt_name=${chapter%%:*}
    position=${chapter#"$prompt_name"}
    position=${position#:}
    if [[ ! " ${CHAPTER_PROMPTS[*]} " == *" $prompt_name "* ]]; then
      echo "ERROR: unknown chapter '$prompt_name' (choose from: ${CHAPTER_PROMPTS[*]})."; exit 1
    fi
    if [[ -n "$position" && "$position" != "end" && ! "$position" =~ ^[1-9][0-9]*$ ]]; then
      echo "ERROR: invalid position '$position' in '$chapter' (use a number starting at 1, or 'end')."; exit 1
    fi
  done
  extra_args+=(--add-chapter "${chapters[@]}")
fi

for pdf_file in "$PDF_DIR"/*.pdf; do
  filename=$(basename "$pdf_file" .pdf)
  # `${extra_args[@]+...}` keeps an empty array from failing under `set -u` in bash 3.2 (macOS)
  ./gemini-pdf2md.py -i "$pdf_file" -o "$OUTPUT_DIR" --extraction-method "$extraction_method" ${extra_args[@]+"${extra_args[@]}"}
  echo "Processed: ${filename}"
  # Wait for the user-defined delay before processing the next file
  sleep "$delay"
done

: << 'END_COMMENT'
REFERENCE:
- ./reading.rename-files.sh
- ../python-llm-ai/gemini-pdf2md.py
- ~/workstation/git-remote-s3/s3-code-sketch/bash/scripts/reading.upload_pdfs_to_s3_with_confirm.sh
END_COMMENT
