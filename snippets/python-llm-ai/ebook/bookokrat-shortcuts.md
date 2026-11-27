---
title: "Bookokrat Keyboard Shortcuts"
subtitle: "A quick reference for a terminal EPUB book reader"
author: "Bookokrat shortcut reference"
date: "2026-11-26"
lang: en
toc: true
geometry: margin=0.75in
fontsize: 10pt
---

# Bookokrat Keyboard Shortcuts

Bookokrat is a terminal EPUB book reader. This guide reorganizes the supplied
shortcut list into a searchable, printable quick reference.

**Project:** [github.com/bugzmanov/bookokrat](https://github.com/bugzmanov/bookokrat)  
**Project overview:** [terminaltrove.com/bookokrat](https://terminaltrove.com/bookokrat/)

## Cheat sheet

### Core controls

| `q` | Quit | `Tab` | Switch panels | `Esc` | Cancel/close |
|---|---|---|---|---|---|
| `?` | Help | `Ctrl+z` | Zen mode | `Space+t` | Theme selector |

### Move and scroll

| `j` / `k` | Down / up | `h` / `l` | Previous / next chapter in reader |
|---|---|---|---|
| `Ctrl+d` / `Ctrl+u` | Half-page down / up | `Ctrl+f` / `Ctrl+b` | Full-page down / up |
| `gg` / `G` | Top / bottom | `Ctrl+o` / `Ctrl+i` | Back / forward in history |

### Search and select

| `/` | Search | `n` / `N` | Next / previous match |
|---|---|---|---|
| `Space+f` | Reopen book-wide search | `Space+F` | New book-wide search |
| `n` | Toggle normal mode | `v` / `V` | Visual character / line selection |
| `y` | Yank selection | `c` or `Ctrl+C` | Copy selection |

### Reader extras

| `Space+s` | Raw HTML | `Space+c` | Copy chapter | `p` | Profiler |
|---|---|---|---|---|---|
| `Space+h` | Reading history | `Space+d` | Book statistics | `Space+o` | Open in OS viewer |
| `a` / `d` | Edit / delete comment | `Space+a` | Comments viewer | `dd` | Delete viewer comment |

> **Context matters:** `h` / `l`, `n`, `Enter`, and `Space+a` have different
> meanings depending on the active panel, search state, or reader mode.

| Key | Action |
|---|---|
| `q` | Quit the application |
| `Tab` | Switch focus between the library/TOC and content panels |
| `Esc` | Clear selection or search; dismiss popups; exit visual mode |
| `Ctrl+z` | Toggle zen mode |
| `?` | Show the help screen |
| `n` | Toggle normal mode in the reader |
| `/` | Start a search |
| `Space+t` | Open the theme selector |

## Global commands

| Shortcut | Action |
|---|---|
| `q` | Quit the application |
| `Tab` | Switch focus between the library/TOC and content panels |
| `Esc` | Clear selection/search or dismiss popups |
| `Ctrl+z` | Toggle zen mode (hide the sidebar and status bar) |
| `?` | Show the help screen |
| `Space+t` | Open the theme selector |
| `+` / `-` | Increase/decrease content margins |

## Favorite shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+z` | Toggle zen mode (hide the sidebar and status bar) |
| `Ctrl+d` / `Ctrl+u` | Scroll half a page down/up |
| `n` | Toggle normal mode (Vim motions, visual selection, and yanking) |
| `v` / `V` *(normal mode)* | Enter visual character/line selection; press `y` to yank or `Esc` to exit |

## Navigation (Vim-style)

| Shortcut | Action |
|---|---|
| `j` / `k` | Move down/up in lists and the reader |
| `h` / `l` | Collapse/expand in the TOC; move to the previous/next chapter in the reader |
| `Ctrl+d` / `Ctrl+u` | Scroll half a page down/up |
| `Ctrl+f` / `Ctrl+b` | Scroll a full page down/up |
| `gg` | Jump to the top |
| `G` | Jump to the bottom |
| `Ctrl+o` / `Ctrl+i` | Jump backward/forward in history |
| `n` | Toggle normal mode |
| `v` / `V` *(normal mode)* | Enter visual character/line selection; `y` yanks and `Esc` exits |

## Search

| Shortcut | Action |
|---|---|
| `/` | Start a search (filter the library/TOC or search in the reader) |
| `n` / `N` | Jump to the next/previous match |
| `Space+f` | Reopen the last book-wide search |
| `Space+F` | Start a fresh book-wide search |

## Library and TOC panel

| Shortcut | Action |
|---|---|
| `Enter` | Open the highlighted book or heading |
| `h` / `l` | Collapse/expand an entry |
| `H` / `L` | Collapse/expand all entries |

## Reader panel

Press `n` to enter or exit the reader's normal mode.

| Shortcut | Action |
|---|---|
| `h` / `l` | Go to the previous/next chapter |
| `{` / `}` | Jump to the previous/next paragraph |
| `w` / `W` / `b` / `e` | Word motions (small/Big-word navigation) |
| `0` / `^` / `$` | Go to line start / first non-space / line end |
| `Ctrl+d` / `Ctrl+u` | Scroll half a page down/up |
| `Ctrl+f` / `Ctrl+b` | Scroll a full page down/up |
| `f` / `F` / `t` / `T` / `;` | Find/till a character and repeat the motion |
| `Space+s` | Toggle raw HTML view |
| `Space+c` | Copy the entire chapter |
| `Space+z` | Copy the debug transcript |
| `c` or `Ctrl+C` | Copy the selection |
| `p` | Toggle the profiler overlay |
| `n` | Toggle normal mode |
| `v` / `V` *(normal mode)* | Enter visual character/line selection; `y` yanks and `Esc` exits |
| `Esc` | Exit visual mode |

## Comments and annotations

| Shortcut | Action |
|---|---|
| `a` | Create or edit a comment on the selection |
| `d` | Delete the comment under the cursor |
| `Space+a` | Open the comments/annotations viewer |
| `dd` | Delete the highlighted comment in the comments viewer |

## Popups and external actions

| Shortcut | Action |
|---|---|
| `Space+h` | Toggle the reading history popup |
| `Space+d` | Show the book statistics popup |
| `Space+a` | Open the comments/annotations viewer |
| `Space+o` | Open the current book in the OS viewer |
| `Enter` | Open an image popup when the cursor is on an image, or activate a popup selection |

## Mode notes

- **Normal mode:** Press `n` in the reader to enable or disable Vim motions,
  visual selection, and yanking.
- **Visual character selection:** Press `v` in normal mode.
- **Visual line selection:** Press `V` in normal mode.
- **Yank:** Press `y` while a visual selection is active.
- **Exit visual mode:** Press `Esc`.

## Overlapping shortcuts

Some keys intentionally have different meanings depending on the active panel
or mode:

- `h` / `l` navigate chapters in the reader, but collapse/expand entries in the
  library and TOC.
- `n` toggles normal mode in the reader, but moves to the next search match
  while searching.
- `Enter` opens books/headings, activates popup selections, and opens images
  when the cursor is on an image.
- `Space+a` opens the comments/annotations viewer, while `a` edits a comment on
  the current selection.
