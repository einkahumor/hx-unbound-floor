# Small tools from the web builder job (2026-12-24 to 27)

They ran on the owner's Mac. Paths to the worktrees in `~/Code` are written into some of them; no Line 6 data is in here.

| File | What it does |
|---|---|
| `merge_docs.py` | during a merge: merges `helix-floor/docs`, with both sides' `file:line` references moved to the merged code first |
| `move_line_refs.py` | after code lines moved: rewrites the documents' references by what `firmware_map.py refs` reports |
| `compare_entries.py A.hxf B.hxf` | which of a firmware's parts differ, and where |
| `num_extra_diff.py A.hxf B.hxf` | bytes of the main program that differ outside `more_ids.py`'s own places |
| `graph_links.py` | a block's parts and how they are wired (the sidechain branch's `scripts/wiring.py` is the tidy one) |
| `list_names.py` | how the key blocks' names come out in the lists |
| `three_models.py` | the main programs of Floor, LT and Rack: disassembly with literals, calls of a routine, places that hold a word |
| `stock_callers.py`, `stock_show.py` | who calls a routine of the main program; disassembly with literals |
