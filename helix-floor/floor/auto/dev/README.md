# Dev helpers from the control-emulation research (2026-12-16/17)

Run from `helix-floor/floor/` (they import `upstream`), reading the stock 3.80.0 file at
`~/Code/Helix_Floor_v3.80.0_0x7d01f5efb.hxf`.

- `fdis.py VA:N ...` disassembles N bytes (Thumb) of Entry 0 at each virtual address, e.g. `fdis.py 2808c140:40`.
- `fcallers.py VA ...` finds bl / b.w calls and literal pointers to the given addresses in Entry 0.
- `montage.py OUT.png A.png B.png ...` puts screenshots side by side, two per row, labelled (needs Pillow).
