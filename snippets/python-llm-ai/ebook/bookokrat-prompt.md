Create a epub, pdf and a markdown file for the following content:

```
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
```

When creating them, make it clear and more readable.
Also create a Cheat Sheet for quick reference for each of the formats (md, epub, and pdf).
