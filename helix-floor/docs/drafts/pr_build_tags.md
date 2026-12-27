<!-- POSTED 2026-12-27 as Suddl3/hx-unbound-floor#122. PR from einkahumor:floor-build-tag (be280ec) to Suddl3:main. Title:
     Build tags: see on the Floor which test build is installed (build_floor2.py --tag) -->

`build_floor2.py --tag ABC1` shows a short tag on the Floor, so you can tell which test build is installed. This is the first of the three things I offered in #76.

| Where | Stock | With `--tag BT1` |
|---|---|---|
| Boot screen | Firmware Version 3.80.0 | BT1 Version 3.80.0 |
| Global Settings | Firmware Version 3.80.0-7d01f5e | BT1 Firmware 3.80.0-7d01f5e |

**Without `--tag` nothing changes:** all 12 reference builds keep their MD5s, and the builder page is as before. The new file is on the page's list only because `build_floor2.py` imports it by name.

**How it works.** A new last stage (`stage_build_tag.py`) replaces two texts in Entry 0, just before packing. The version numbers and the build hash stay as they are. It checks that the stock texts are there and that nothing else changed, and refuses an image that already has a tag. A tag has 1 to 9 characters. `--mix all` and `--mix A,B` refuse `--tag`, so the reference table stays untagged.

**Tested**
- On my Floor: `SPMN --tag BT1`, built on `main` of 2026-12-21. The tag shows in both places, also after a power cycle, and my scripted checks of screens, keys and settings passed. Of 27 audio checks 26 passed; the other missed a limit I had set too tight, and passed in another run.
- Since then I've only merged today's `main`. That build hasn't been on a Floor, but the tag stage is the same file.
- `tests/test_floor_build_tag.py` is new. Details: `helix-floor/docs/BUILD_TAG.md`.

**Next, each in its own PR:** the other two from #76, more choices for Headphones Monitor and the Sidechain blocks. I'm testing both together with NAM Full on my Floor first.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_011FHszZu83rZUAeT8UV459K
