"""floor-web/floor-worker.js, the in-browser Floor build: it loads every Python module the build's scripts import.
A module missing from its SOURCES list fails only in the browser (the Pyodide run cannot fetch it), so check here.
FULL_SOURCES (NAM Full's modules) are fetched only for a NAM Full build; SOURCES alone build every other mix.
Each mix (a letter per option, the worker's mixOf) is the file build_floor2.py --mix builds on a PC; REFERENCE holds the MD5s
of a short list of them (builder_references.REFERENCE_MIXES), and a build of any other mix reports reference "none"."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WORKER = (ROOT / "floor-web/floor-worker.js").read_text(encoding="utf-8")
DIRS = ("helix-floor/floor", "helix-floor/models", "tools", "tools/sharc")
NOT_IN_BROWSER = {"capstone", "bench2", "look_boot", "look_panel", "zig_env", "metro_m4", "metro_mode"}
                                                     # capstone: stubbed (listing only); bench2: the kernels' --bench only;
                                                     # look_boot: compiles Look A's parts (zig), the browser uses them prebuilt;
                                                     # zig_env: the environment of a zig call (only code that starts zig imports it);
                                                     # look_panel, metro_m4, metro_mode: what metronome._compile and
                                                     # browse_prebuilt's compiles need (zig); the browser uses the
                                                     # prebuilt modules (metro_prebuilt, browse_prebuilt)


def listed(name="SOURCES"):
    """The files of one of the worker's fetch lists: SOURCES (every build), FULL_SOURCES (NAM Full builds only)."""
    return set(re.findall(r'"((?:helix-floor|tools)/[\w/.-]+)"', WORKER.split(f"var {name} = [")[1].split("];")[0]))


def all_listed():
    return listed() | listed("FULL_SOURCES")


def local_module(name):
    for d in DIRS:
        if (ROOT / d / f"{name}.py").is_file():
            return f"{d}/{name}.py"
    return None


def test_listed_files_exist():
    assert all((ROOT / p).is_file() for p in all_listed())


def test_sources_cover_every_import():
    have = all_listed()
    need, todo = set(), [p for p in have if p.endswith(".py")]
    while todo:
        text = (ROOT / todo.pop()).read_text(encoding="utf-8")
        names = re.findall(r"^\s*import (\w+)", text, re.M) + re.findall(r"^\s*from (\w+) import", text, re.M)
        for name in set(names) - NOT_IN_BROWSER:
            path = local_module(name)
            if path and path not in need:
                need.add(path)
                todo.append(path)
    assert not need - have, f"missing from floor-worker.js SOURCES: {sorted(need - have)}"


def test_data_files_listed():
    """The stages also read assembled modules and data beside them; each must be fetched too."""
    have = all_listed()
    for p in [p for p in have if p.startswith("helix-floor/floor/") and p.endswith(".py")]:
        text = (ROOT / p).read_text(encoding="utf-8")
        for name in re.findall(r'os\.path\.join\(HERE, "m4", "(\w+\.(?:bin|json))"\)', text):
            assert f"helix-floor/floor/m4/{name}" in have, f"{p} reads m4/{name}"
    assert (ROOT / re.search(r'var SPLASH = "([^"]+)"', WORKER).group(1)).is_file()


def test_lite_variants_listed():
    """NAM_STORE_LITE's modules (m4/<name>_lite.bin and .json: the store, the core, AFB, the IR filter, the title) are read
    by name through the Full-only module's path (nam_store / nam_afb / ir_filter / nam_title derive it), so the pattern check
    above cannot see them: every committed *_lite file in m4 must be listed, and every listed one must exist."""
    have = all_listed()
    lite = sorted(p.name for p in (ROOT / "helix-floor/floor/m4").glob("*_lite.*") if p.suffix in (".bin", ".json"))
    assert {"ir_filter_lite.bin", "nam_title_lite.bin", "nam_store_cmd_lite.bin", "nam_store_emmc_lite.bin",
            "nam_afb_lite.bin"} <= set(lite), lite
    for name in lite:
        assert f"helix-floor/floor/m4/{name}" in have, f"m4/{name} is not in floor-worker.js's data list"
    for p in have:
        if "_lite." in p:
            assert (ROOT / p).is_file(), p


def test_store_modules_load_with_the_page():
    """The lite store (C, stage_store): its modules are fetched at page load (SOURCES, every build),
    not with NAM Full's: the feed host (nam_afb.py, its source's state-block equates, the host bins and its debug twin's),
    the lite command module and core, the lite title and filter (the lite filter checks ir_filter.s's store equates,
    ir_filter.check_store_constants). AFB itself (nam_afb.bin, nam_afb_lite.bin) and the
    Full-only title (nam_title.bin) stay NAM Full's."""
    base, full = listed(), listed("FULL_SOURCES")
    m4 = "helix-floor/floor/m4/"
    store = {"helix-floor/floor/nam_afb.py", "helix-floor/floor/nam_title.py", m4 + "nam_afb.s", m4 + "ir_filter.s"} | \
        {m4 + n + x for n in ("nam_afb_host", "nam_afb_host_debug", "nam_store_cmd_lite", "nam_store_emmc_lite",
                              "nam_title_lite", "ir_filter_lite") for x in (".bin", ".json")}
    assert store <= base, sorted(store - base)
    assert {m4 + n + x for n in ("nam_afb", "nam_afb_lite", "nam_title") for x in (".bin", ".json")} <= full
    assert {p for p in (ROOT / "helix-floor/floor/m4").glob("nam_afb_host*")} == \
        {ROOT / p for p in store if "nam_afb_host" in p}


def test_look_a_parts_listed():
    """stage_look.py reads its prebuilt parts as m4/look_a.json lists them; each must be fetched, and match its MD5."""
    import hashlib
    import json
    have = listed()
    man = json.loads((ROOT / "helix-floor/floor/m4/look_a.json").read_text(encoding="utf-8"))
    entries = list(man["parts"].values()) + [man["reset"], man["m0"]] + list(man["boot"].values())
    assert "helix-floor/floor/m4/look_a.json" in have
    for e in entries:
        p = f"helix-floor/floor/m4/{e['file']}"
        assert p in have, f"{p} not in SOURCES"
        assert hashlib.md5((ROOT / p).read_bytes()).hexdigest() == e["md5"], p


def metro_prebuilt():
    sys.path.insert(0, str(ROOT / "helix-floor/floor"))
    import metro_prebuilt as mp
    return mp


def test_metronome_parts_listed():
    """The metronome's prebuilt parts as m4/metronome.json lists them: one module per place, each fetched and matching
    its MD5, with no file left over; and every sound the bank reads."""
    mp, have, m4 = metro_prebuilt(), listed(), "helix-floor/floor/m4/"
    man = json.loads((ROOT / m4 / "metronome.json").read_text(encoding="utf-8"))
    assert list(man["modules"]) == [mp.key(*p) for p in mp.PLACES] and len(mp.PLACES) == 11
    files = [man["engine"]["file"]] + [e["file"] for e in man["modules"].values()]
    assert files == [mp.file_of(p) for p in (None,) + mp.PLACES]
    assert {m4 + f for f in files} | {m4 + "metronome.json"} <= have
    assert {p.name for p in (ROOT / m4).glob("metronome_*.bin")} == set(files[1:])
    mp.engine()
    for at, target in mp.PLACES:
        mp.module(at, target)                            # (checks its MD5 and length)
    sounds = "helix-floor/floor/sounds/metronome/"
    assert {p for p in have if p.startswith(sounds)} == {sounds + p.name for p in (ROOT / sounds).glob("*.wav")}


def test_metronome_parts_not_stale():
    """The metronome's parts were compiled from the sources, settings and addresses as they are now (no compiler needed:
    metro_prebuilt.inputs). Else: metro_prebuilt.py --prebuild."""
    pytest.importorskip("msgpack")                       # (look_boot's live tools import it)
    mp = metro_prebuilt()
    man = mp.manifest()
    stale = [] if mp.inputs() == man["engine"]["inputs"] else ["the click engine"]
    stale += [mp.key(*p) for p in mp.PLACES if mp.inputs(*p) != man["modules"][mp.key(*p)]["inputs"]]
    assert not stale, f"metronome parts out of date: {stale}: run helix-floor/floor/metro_prebuilt.py --prebuild"


def test_metronome_unknown_place_is_refused():
    """A build that puts the module where no prebuilt one is says so, with what to do; it never carries another place's."""
    with pytest.raises(SystemExit, match=r"no prebuilt metronome module .* --prebuild"):
        metro_prebuilt().module(0x100119A8)


@pytest.mark.slow
def test_metronome_parts_are_a_fresh_compile():
    """Every part compiled again == the committed file, its symbols and its inputs (needs the zig they were made with)."""
    pytest.importorskip("ziglang")
    mp = metro_prebuilt()
    if mp.zig_version() != mp.manifest()["zig"]:
        pytest.skip(f"the metronome's parts were made with zig {mp.manifest()['zig']}, this is {mp.zig_version()}")
    r = subprocess.run([sys.executable, "metro_prebuilt.py", "--check"], cwd=ROOT / "helix-floor/floor",
                       capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout + r.stderr


def browse_prebuilt():
    sys.path.insert(0, str(ROOT / "helix-floor/floor"))
    import browse_prebuilt as bp
    return bp


def test_browsing_parts_listed():
    """Browsing settings' prebuilt parts as m4/browse.json lists them: each fetched and matching its MD5, and each of the
    screen module's two at the place of the part it stands in for (m4/look_a.json)."""
    bp, have, m4 = browse_prebuilt(), listed(), "helix-floor/floor/m4/"
    man = json.loads((ROOT / m4 / "browse.json").read_text(encoding="utf-8"))
    assert {n: e["file"] for n, e in man["parts"].items()} == bp.FILES
    assert {m4 + f for f in bp.FILES.values()} | {m4 + "browse.json"} <= have
    bp.module()                                          # (checks its MD5)
    look = json.loads((ROOT / m4 / "look_a.json").read_text(encoding="utf-8"))["parts"]
    assert {n: at for n, (at, _) in bp.looks().items()} == {n: int(look[n]["at"], 16) for n in bp.LOOKS}


def test_browsing_parts_not_stale():
    """They were compiled from the sources, settings and addresses as they are now (no compiler needed:
    browse_prebuilt.stale). Else: browse_prebuilt.py --prebuild."""
    stale = browse_prebuilt().stale()
    assert not stale, f"browsing settings' parts out of date: {stale}: run helix-floor/floor/browse_prebuilt.py --prebuild"


@pytest.mark.parametrize("name, part", [("browse_picker.c", "module"), ("browse_rows.h", "both"), ("look_panel.c", "looks")])
def test_browsing_parts_stale_is_reported(tmp_path, monkeypatch, name, part):
    """A changed source is named, also one that another includes; line endings alone are no change."""
    bp = browse_prebuilt()
    shutil.copytree(bp.M4, tmp_path / "m4")
    real = bp._source
    moved = lambda p: real(str(tmp_path / "m4" / Path(p).name) if Path(p).parent.name == "m4" else p)    # noqa: E731
    monkeypatch.setattr(bp, "_source", moved)
    f = tmp_path / "m4" / name
    text = f.read_bytes().replace(b"\r\n", b"\n")
    f.write_bytes(text.replace(b"\n", b"\r\n"))
    assert bp.stale() == []
    f.write_bytes(text + b"/* */\n")
    assert bp.stale() == ["m4/" + name]
    was, now = bp.manifest()["inputs"], bp.inputs()
    assert [p for p in now if now[p] != was[p]] == (["module", "looks"] if part == "both" else [part])


def test_browsing_changed_setting_is_reported(monkeypatch):
    """The settings' fields are part of the module's command: a changed delay makes it stale, with no source changed."""
    bp = browse_prebuilt()
    import browse_settings
    monkeypatch.setattr(browse_settings, "DELAYS_MS", (0, 0, 400, 1000, 1500, 2000, 3000, 5000))
    assert bp.stale() == ["the module's command"]


@pytest.mark.slow
def test_browsing_parts_are_a_fresh_compile():
    """Every part compiled again == the committed file, its symbols and its inputs (needs zig)."""
    pytest.importorskip("ziglang")
    r = subprocess.run([sys.executable, "browse_prebuilt.py", "--check"], cwd=ROOT / "helix-floor/floor",
                       capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout + r.stderr


def test_look_a_parts_not_stale():
    """The prebuilt parts were made from the sources as they are now (else: stage_look.py --prebuild)."""
    import json
    import sys
    sys.path.insert(0, str(ROOT / "helix-floor/floor"))
    import stage_look
    man = json.loads((ROOT / "helix-floor/floor/m4/look_a.json").read_text(encoding="utf-8"))
    assert man["sources"] == stage_look.sources_md5(), "Look A's sources changed: run stage_look.py --prebuild"


def test_look_a_nam_parts():
    """The NAM_AMP_LIST builds' Look A parts (a local option, not the page's): made from the sources as they are now,
    their MD5s as listed, begun as the default parts (the boot code checks the first word)."""
    import hashlib
    import json
    import sys
    sys.path.insert(0, str(ROOT / "helix-floor/floor"))
    import stage_look
    m4 = ROOT / "helix-floor/floor/m4"
    man = json.loads((m4 / "look_a.json").read_text(encoding="utf-8"))
    for tag in ("nam", "note", "nam_note"):         # look_panel.py's VARIANTS (NAM_AMP_LIST, NAM_FULL_NOTE, both)
        nam = json.loads((m4 / f"look_a_{tag}.json").read_text(encoding="utf-8"))
        assert nam["sources"] == stage_look.sources_md5(), "Look A's sources changed: run look_panel.py --variants"
        for name, e in nam["parts"].items():
            data = (m4 / e["file"]).read_bytes()
            assert hashlib.md5(data).hexdigest() == e["md5"], e["file"]
            assert e["at"] == man["parts"][name]["at"]
            assert data[:4] == (m4 / man["parts"][name]["file"]).read_bytes()[:4], name


PAGE = (ROOT / "floor-web/index.html").read_text(encoding="utf-8")
UPSTREAM_BUILDS = ("SMNLFIV", "SPMNLV")                # upstream's page has these two only; ours has a box per option


def page_mixes():
    """Every mix the page can build of upstream's options, in the page's order (REFERENCE's short list keeps it)."""
    s3 = ["", "S", "P", "M", "SP", "SM", "PM", "SPM"]
    mixes = s3 + [m + "N" for m in s3]
    mixes += [m + "L" for m in mixes if "M" in m]           # Look A needs the meter
    mixes += [m + "C" for m in mixes] + \
        [m + "F" for m in mixes if "P" not in m]            # the store; NAM Full (it has the store, and NAM Pedal and Lite blocks)
    mixes += [m + "I" for m in mixes]                       # the filter: with every mix
    mixes += [m + "V" for m in mixes if "M" in m]           # live look needs the meter too
    return [m for m in mixes if not needs_store(m)]


def needs_store(mix):
    """Look A, NAM Pedal and Lite blocks and the filter, with names or live look: they fit only with the store (C or F)."""
    return set("PLI") <= set(mix) and bool(set("NV") & set(mix)) and not set("CF") & set(mix)


def reference(name="REFERENCE"):
    return re.findall(r'"([A-Z0-9]*)": "([0-9a-f]{32})"', WORKER.split(f"var {name} = {{")[1].split("};")[0])


def short_list():
    sys.path.insert(0, str(ROOT / "helix-floor/scripts"))
    import builder_references as br
    return list(br.REFERENCE_MIXES)


def our_short_list():
    """Ours beside them (build_floor2.our_mixes' letters: D W U K O H 5)."""
    sys.path.insert(0, str(ROOT / "helix-floor/scripts"))
    import builder_references as br
    return list(br.OUR_REFERENCE_MIXES)


def our_mixes():
    return build_floor2().our_mixes()


def test_page_mixes():
    """194 mixes: 74 without the store, 80 with it (C), 40 with NAM Full (F, which has the store)."""
    mixes = page_mixes()
    assert len(mixes) == 194
    assert (sum(not set("CF") & set(m) for m in mixes), sum("C" in m for m in mixes), sum("F" in m for m in mixes)) == \
        (74, 80, 40)
    assert all(m.replace("C", "") in mixes or needs_store(m.replace("C", "")) for m in mixes if "C" in m)


def test_every_short_list_mix_has_a_reference():
    """REFERENCE is the short list (builder_references.REFERENCE_MIXES), every one a mix the worker builds, in its
    order: builder_references.py writes it."""
    short = short_list()
    assert [m for m, _ in reference()] == [m for m in page_mixes() if m in short] + our_short_list()
    assert len(short) == len(set(short)) and set(our_short_list()) <= set(our_mixes())
    assert set(short) <= set(page_mixes()) and 10 <= len(short) <= 12


def test_short_list_covers_the_options():
    """The short list holds the all-in-one (SMNLFIV), the fullest build without a store (SPMNLV): the page's
    two builds; the mix with no options, SPMC, SPMN and MNLFI; between them every option letter is on in one mix and off
    in another, all three store states are built (none, C, F), and NAM Pedal both with and without the store."""
    short = short_list()
    page = (ROOT / "floor-web/index.html").read_text(encoding="utf-8")
    default = mix_of({o: True for o in re.findall(r'data-opt="(\w+)" checked', page) if o != "nam"})
    assert default == "SPMNU" and default in our_short_list()
    for mix in ("SMNLFIV", "SPMNLV", "", "SPMC", "SPMN", "MNLFI"):
        assert mix in short, mix
    for c in "DWUKOH5":
        assert any(c in m for m in our_short_list()), c
    for c in "SPMNLCFIV":
        assert any(c in m for m in short) and any(c not in m for m in short), c
    assert any(not set("CF") & set(m) for m in short) and any("C" in m for m in short) and any("F" in m for m in short)
    assert any("P" in m and "C" in m for m in short) and any("P" in m and "C" not in m for m in short)


def test_references_are_built():
    """No placeholder left in REFERENCE: builder_references.py writes every mix's MD5 from a real build."""
    assert [m for m, v in reference() if v == "0" * 32] == []


def test_references_are_for_these_build_inputs():
    """REFERENCE was built from the files the worker fetches as they are now (issue #67: #66 changed every image and the
    table stayed, so every browser build said "not the same file"). CI has no stock firmware to rebuild with, so it
    checks the inputs' fingerprint instead."""
    import sys
    sys.path.insert(0, str(ROOT / "helix-floor/scripts"))
    import builder_references as br
    _, recorded = br.recorded()
    now = br.fingerprint()
    assert recorded == now, (f"the build inputs changed (INPUTS_SHA256 {recorded}, now {now}): regenerate the references "
                             "with python helix-floor/scripts/builder_references.py <stock Helix_Floor_v3.80.0 .hxf>")


def test_fingerprint_covers_what_the_worker_fetches():
    import sys
    sys.path.insert(0, str(ROOT / "helix-floor/scripts"))
    import builder_references as br
    fetched = all_listed() | {re.search(rf'var {n} = "([^"]+)"', WORKER).group(1) for n in ("NAMES_CSV", "SPLASH")}
    models = re.search(r"var MODEL_SOURCES = \[(.*?)\];.*?var MODEL_TABLES = \{(.*?)\};", WORKER, re.S)      # (LT and Rack)
    fetched |= {f for part in models.groups() for f in re.findall(r'"([\w./-]+/[\w./-]+)"', part)}
    assert set(br.inputs()) == fetched
    assert set(re.findall(r'(?<!function )\bput\((\w+)', WORKER)) <= {"SOURCES", "FULL_SOURCES", "NAMES_CSV", "SPLASH", "f"}
    assert br.page_mixes() == page_mixes() and br.mixes() == [m for m, _ in reference()]


def test_page_toggles_match_the_worker():
    page = (ROOT / "floor-web/index.html").read_text(encoding="utf-8")
    assert re.findall(r'data-opt="(\w+)" checked', page) == ["splash", "pedal", "meter", "focus", "names", "fixes"]
    floor = ["splash", "pedal", "meter", "focus", "names", "look", "store", "full", "filter", "live", "input"]
    assert re.findall(r'<input type="checkbox" data-opt="(\w+)"', page) == ["unbound"] + floor + ["fixes"]     # (unbound: LT and Rack)
    # in every HX Unbound build, no choice on the page: the sidechain blocks, SC Listen Output, Headphones Monitor (not on the LT)
    standard = ["key", "keymore", "keyout", "phones"]
    assert "options.key = options.keymore = options.keyout = u; options.phones = u && model !== \"Helix_LT\";" in page and "\n  standard(options);\n" in page
    assert sorted(o for o, _ in js_letters()) == sorted(floor + standard + ["fixes"])
    # live look: the bridge port (with its reply lock) and per-block looks together, behind one toggle that needs the meter
    assert 'live: { NAM_BRIDGE_PORT: "1", NAM_BLOCK_LOOK: "1" }' in WORKER
    assert 'if (options.live && !(options.meter && options.focus)) throw new Error(' in WORKER
    assert not re.search(r"NAM_BRIDGE_PORT|NAM_BLOCK_LOOK", WORKER.split("var BASE_ENV")[1].split("};")[0])
    # one option builds the NAM Pedal and the NAM Lite 16 / 14 blocks together (layer code laid out for the pedal kernel)
    assert 'pedal: { NAM_PEDAL: "1", NAM_LAYERS: "1" }' in WORKER
    assert "NAM_LAYERS" not in WORKER.split("var BASE_ENV")[1].split("};")[0]


@pytest.fixture(scope="module")
def test_developer_file_is_handed_out():
    """stage_main writes <image>.live.json (the live tools' addresses); the page offers it beside the firmware, as
    build_floor2.py writes <out.hxf>.live.json, so a builder-page firmware works with helix-floor/floor/auto's tools."""
    assert '.live.json"' in WORKER and "more.live.hxf_md5 = sum" in WORKER and "live: live," in WORKER
    page = (ROOT / "floor-web/index.html").read_text(encoding="utf-8")
    assert 'id="liveLink"' in page and 'id="devBox"' in page and '".live.json"' in page


def test_the_plain_mirrors_place():
    """stage_main leaves the module's usual place empty when the one with the pedal over USB doesn't fit there (M5)."""
    src = (ROOT / "helix-floor/floor/screen_mirror.py").read_text(encoding="utf-8")
    assert int(re.search(r"^PLAIN_LEN = (\d+)", src, re.M)[1]) == (ROOT / "helix-floor/floor/m4/floor_mirror.bin").stat().st_size


def test_hidden_rows_stay_hidden():
    """The download row is hidden when a build differs from its reference; a display rule on .row must not show it."""
    assert re.search(r"^\[hidden\] \{ display: none !important; \}", PAGE, re.M)


def test_dma_abort_fix_stays_on():
    """NAM_PR1=0 builds the kernel without PR #1 (wait for DMA to be idle before clearing an aborted transfer)."""
    assert "NAM_PR1" not in WORKER


def test_tested_mixes_are_their_reference_build():
    """A mix marked as run on a Floor must be the exact file the page builds for it (its reference MD5)."""
    ref, tested = dict(reference()), dict(reference("TESTED"))
    assert all(ref.get(mix) == md5 for mix, md5 in tested.items()), tested


def test_tested_mixes_are_on_the_short_list():
    """Only a short-list mix can be marked as run on a Floor: any other has no reference build to pin its file."""
    assert set(dict(reference("TESTED"))) <= set(short_list() + our_short_list())


# ---- the worker's tables, read from its source (the way build_floor2.py --mix must read them: test_full_mix_env)

def js_object(name):
    """A flat `var NAME = { KEY: "value", ... };` table."""
    return dict(re.findall(r'(\w+): "([^"]*)"', re.search(r"var " + name + r" = \{(.*?)\n\};", WORKER, re.S)[1]))


def js_toggles():
    """TOGGLE_ENV: option -> its variables."""
    body = re.search(r"var TOGGLE_ENV = \{(.*?)\n\};", WORKER, re.S)[1]
    return {o: dict(re.findall(r'(\w+): "([^"]*)"', v)) for o, v in re.findall(r"(\w+): \{([^}]*)\}", body)}


def js_letters():
    """mixOf: [(option, its letters)] in the mix's letter order. The meter and Focus View share one place: M both, D the
    meter alone, W Focus View alone."""
    body = re.search(r"function mixOf\(o\) \{(.*?)\n\}", WORKER, re.S)[1]
    pair = '(o.meter && o.focus ? "M" : o.meter ? "D" : o.focus ? "W" : "")'
    assert body.count(pair) == 1
    out = []
    for o, letter in re.findall(r'o\.(\w+) \? "(\w)"', body.replace(pair, '(o.PAIR ? "M" : "")')):
        out += [("meter", "MD"), ("focus", "MW")] if o == "PAIR" else [(o, letter)]
    return out


def options(mix):
    return {o: bool(set(letters) & set(mix)) for o, letters in js_letters()}


def mix_of(opts):
    """The worker's mixOf, for a dict of options."""
    pair = {(True, True): "M", (True, False): "D", (False, True): "W", (False, False): ""}
    on = lambda o: bool(opts.get(o))   # noqa: E731
    return "".join(pair[on("meter"), on("focus")] if o == "meter" else "" if o == "focus" else letters if on(o) else ""
                   for o, letters in js_letters())


def nam_feature_letters():
    """namFeatures: the letters of the options that must all be on for the NAM features (an `o.x && o.y` body only)."""
    body = re.search(r"function namFeatures\(o\) \{ return !!\(([^)]*)\); \}", WORKER)[1]
    opts = [x.strip() for x in body.split("&&")]
    assert all(re.fullmatch(r"o\.\w+", x) for x in opts), body
    letters = dict(js_letters())
    return "".join(sorted(letters[x[2:]] for x in opts))


def worker_env(mix):
    """The environment the worker sets for a mix, from its tables (envOf): BASE_ENV plus each option's TOGGLE_ENV; with
    NAM Full the store's too, less FULL_DROPS."""
    env = js_object("BASE_ENV")
    toggles = js_toggles()
    for o, on in options(mix).items():
        if on:
            env.update(toggles.get(o, {}))
    assert "if (o.focus && !o.meter) Object.assign(env, TOGGLE_ENV.focusOnly);" in WORKER
    if "W" in mix:
        env.update(toggles["focusOnly"])
    if "F" in mix:
        env.update(toggles["store"])
        for k in re.findall(r'"(\w+)"', re.search(r"var FULL_DROPS = \[(.*?)\];", WORKER, re.S)[1]):
            del env[k]
    if set(nam_feature_letters()) <= set(mix):   # (envOf: namFeatures(o) -> NAM_FEATURES)
        env.update(js_object("NAM_FEATURES"))
    assert 'env.METRO_MIX = mixOf(o).replace("W", "M");' in WORKER
    env["METRO_MIX"] = mix.replace("W", "M")     # (the metronome's stage reads the mix's letters)
    return env


def build_floor2():
    sys.path.insert(0, str(ROOT / "helix-floor/floor"))
    import build_floor2 as b
    return b


NAMES_CSV = re.search(r'var NAMES_CSV = "([^"]+)"', WORKER)[1]
SPLASH = re.search(r'var SPLASH = "([^"]+)"', WORKER)[1]
CLI_ONLY = ("NAM_DSP_OPT", "NAM_SPLASH", "NAM_USB_FIX")   # the worker's own stages (the faster DSP code, the boot screen) for a mix
                                           # without F; build_floor2.py --mix runs them from these variables


STORE_PROFILE = ("NAM_STORE_LITE", "NAM_STORE_TITLE", "NAM_LITE_POOL", "NAM_RELEASE")   # the lite store's release


def test_full_mix_env():
    """For every mix, build_floor2.py --mix sets the worker's environment (parsed from both): BASE_ENV, the four base
    settings NAM Full replaces and the lite store's profile dropped with NAM Full, each option's variables. Every mix has
    the model tables in SDRAM (BASE_ENV); a mix with the store (C) or NAM Full has the captures store, and with C the lite
    store's release profile too (build_floor2.store_mix_env: the Lite kinds, the store's title, the Lite kernels on the
    pool), so its NAM A2 Lite, Pedal and Lite 16 / 14 blocks play from the store. A mix with neither has none of the
    store's variables: its NAM blocks play from User IR slots. The CLI adds only the variables of the worker's own
    stages, and names the same files."""
    b = build_floor2()
    assert b.page_mixes() == page_mixes()
    for mix in page_mixes() + our_mixes():
        cli, w = b.mix_env(mix), worker_env(mix)
        assert ("NAM_USB_FIX" in cli) == ("U" in mix) and "NAM_PHONES_DIGITAL" not in w, mix
        assert cli["NAM_DSP_OPT"] == "1", mix        # every mix has the faster DSP code, NAM Full too
        assert ("NAM_SPLASH" in cli) == ("S" in mix), mix
        if "S" in mix:
            assert Path(cli["NAM_SPLASH"]).samefile(ROOT / SPLASH)
        assert ("NAM_NAMES" in cli) == ("NAM_NAMES" in w) == ("N" in mix), mix
        assert ("NAM_IR_FILTER" in cli) == ("NAM_IR_FILTER" in w) == ("I" in mix), mix
        if "N" in mix:                           # the worker copies the CSV to /work/names.csv
            assert Path(cli["NAM_NAMES"]).samefile(ROOT / NAMES_CSV) and w["NAM_NAMES"] == "/work/names.csv"
        drop = set(CLI_ONLY) | {"NAM_NAMES"}
        assert {k: v for k, v in cli.items() if k not in drop} == {k: v for k, v in w.items() if k not in drop}, mix
        assert w["METRONOME"] == "1" and w["METRO_MIX"] == mix.replace("W", "M"), mix          # every mix has the metronome
        assert w["BROWSE"] == "1", mix                                       # and browsing settings
        for fix in ("NAM_3BAND_FIX", "NAM_HDRIVE_FIX"):                      # Line 6's own faults: with U only
            assert w.get(fix) == ("1" if "U" in mix else None), mix
        assert w["NAM_TABLES_SDRAM"] == "1" and "NAM_STORE_DEBUG" not in w and "NAM_AFB" not in w, mix
        if "C" in mix or "F" in mix:
            assert w["NAM_STORE_CMD"] == w["NAM_STORE_EMMC"] == "1", mix
        else:                                    # no store: no store variable at all
            assert not (set(b.MIX_STORE) | set(STORE_PROFILE) | {"NAM_STORE_DEBUG"}) & set(w), (mix, w)
        if "F" in mix:
            assert w["NAM_TABLES_SDRAM"] == "1" and not {"NAM_PAIR", "NAM_NOSENT", "NAM_LB_B0", "NAM_DSP_COST",
                                                         "NAM_PEDAL", "NAM_LAYERS"} & set(w), (mix, w)
            assert not set(STORE_PROFILE) & set(w), (mix, w)      # (NAM Full: --full's own profile)
        elif "C" in mix:
            assert {k: w.get(k) for k in STORE_PROFILE} == dict.fromkeys(STORE_PROFILE, "1") == \
                b.store_mix_env({}), (mix, w)


QUALIFY = ("SMNLFIV", "MNLFI", "SMNLF", "MLF", "SMLFV", "MNLFV")
NOT_QUALIFY = ("", "F", "SMNFIV", "PMNLCIV", "SPMNLV", "MNLCIV", "SMNLCI", "MNLI")


def test_nam_features_rule():
    """The NAM features (NAM amp list, "Used by NAM Full", NAM in violet, the version knob) are on in every mix with NAM
    Full and the new screens and in no other, by one rule: build_floor2.nam_features (NAM_FEATURE_LETTERS) and the
    worker's namFeatures, with the same variables (NAM_FEATURES). A mix that has them has all four; one without has
    none."""
    b = build_floor2()
    assert nam_feature_letters() == "".join(sorted(b.NAM_FEATURE_LETTERS)) == "FL"
    assert js_object("NAM_FEATURES") == dict.fromkeys(b.NAM_FEATURES, "1")
    assert set(b.NAM_FEATURES) == {"NAM_AMP_LIST", "NAM_FULL_NOTE", "NAM_VIOLET", "NAM_VERSION_KNOB"}
    assert "if (namFeatures(o)) Object.assign(env, NAM_FEATURES);" in WORKER
    mixes = page_mixes()
    assert set(QUALIFY) | set(NOT_QUALIFY) <= set(mixes)
    for mix in mixes:
        on = b.nam_features(mix)
        assert on == ("F" in mix and "L" in mix), mix
        assert not (on and mix in NOT_QUALIFY or not on and mix in QUALIFY), mix
        for env in (b.mix_env(mix), worker_env(mix)):
            got = {k: env.get(k) for k in b.NAM_FEATURES}
            assert got == dict.fromkeys(b.NAM_FEATURES, "1" if on else None), (mix, got)
    assert sum(b.nam_features(m) for m in mixes) == 16
    on_list = [m for m in short_list() if b.nam_features(m)]
    assert on_list == ["SMNLF", "MNLFI", "SMNLFIV"], on_list


def test_nam_features_off_takes_what_needs_it():
    """NAM_AMP_LIST=0 (or another of them) in the shell builds a mix without it and without what needs it (the violet
    needs the amp list and the note, the version knob the amp list); unset or 1 leaves them on."""
    b = build_floor2()
    assert b.nam_features_off({}) == [] and b.nam_features_off(dict.fromkeys(b.NAM_FEATURES, "1")) == []
    assert b.nam_features_off({"NAM_AMP_LIST": "0"}) == ["NAM_AMP_LIST", "NAM_VIOLET", "NAM_VERSION_KNOB"]
    assert b.nam_features_off({"NAM_FULL_NOTE": "0"}) == ["NAM_FULL_NOTE", "NAM_VIOLET"]
    assert b.nam_features_off({"NAM_VIOLET": "0", "NAM_AMP_LIST": "1"}) == ["NAM_VIOLET"]
    assert b.nam_features_off({"NAM_VERSION_KNOB": ""}) == ["NAM_VERSION_KNOB"]
    assert b.nam_features_off({"NAM_AMP_LIST": "0", "NAM_FULL_NOTE": "0"}) == list(b.NAM_FEATURES)


@pytest.mark.parametrize("mix,var", [("PMNLCIV", "NAM_AMP_LIST"), ("MNLCIV", "NAM_AMP_LIST"), ("SMNFIV", "NAM_VIOLET"),
                                     ("none", "NAM_FULL_NOTE"), (None, "NAM_AMP_LIST")])
def test_nam_features_refused_where_they_do_not_fit(tmp_path, mix, var):
    """One of them =1 by hand on a mix without F and L (or without --mix) stops before any work, in plain words (not
    amp_list's "folder item 1 is not a NAM model" or "the boot stub is not stage_full's" minutes later)."""
    argv = [sys.executable, str(ROOT / "helix-floor/floor/build_floor2.py"), str(tmp_path / "no-stock.hxf")] + \
        (["--mix", mix] if mix else [])
    env = {k: v for k, v in os.environ.items() if not k.startswith(("NAM_", "LOOK_", "FN6", "METRO", "BROWSE"))}
    r = subprocess.run(argv, capture_output=True, text=True, timeout=120,
                       env=dict(env, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", **{var: "1"}))
    assert r.returncode != 0 and "Traceback" not in r.stderr, r.stderr[-2000:]
    assert f"{var}=1: the NAM amp list" in r.stderr and "NAM Full (F) and the new screens (L)" in r.stderr, r.stderr
    assert ("has no --mix" if mix is None else f"--mix {mix} has no ") in r.stderr, r.stderr
    assert "$ " not in r.stdout, r.stdout                 # (no stage ran)


def test_amp_list_picker_pin():
    """The web builder has no capstone: amp_list's PICK_RET_PINNED gives Browsing's prebuilt module's picker return,
    and it is what the capstone scan finds in that module (the scan is the authority; a new module needs a new pin)."""
    pytest.importorskip("capstone")
    sys.path.insert(0, str(ROOT / "helix-floor/floor"))
    import amp_list as al
    import browse
    code, syms = browse.build()
    md5 = hashlib.md5(code).hexdigest()
    assert md5 in al.PICK_RET_PINNED, f"Browsing's module {md5} is not pinned in amp_list.PICK_RET_PINNED"
    assert al.picker_return_in(code, browse.BASE, syms)[0] == al.PICK_RET_PINNED[md5]


def test_store_mix_is_the_mix_without_store_plus_the_store():
    """C adds exactly the store's variables (MIX_STORE and store_mix_env's): a mix with C is the same mix without it
    plus those, in build_floor2.py and in the worker alike; a mix without the store has none of them."""
    b = build_floor2()
    store = dict(dict.fromkeys(b.MIX_STORE, "1"), **b.store_mix_env({}))
    assert store == js_toggles()["store"]
    for mix in page_mixes():
        if "C" in mix and mix.replace("C", "") in page_mixes():
            off = mix.replace("C", "")
            assert b.mix_env(mix) == dict(b.mix_env(off), METRO_MIX=mix, **store), mix
            assert worker_env(mix) == dict(worker_env(off), METRO_MIX=mix, **store), mix
            assert not set(store) & set(b.mix_env(off)), mix


def test_full_mix_is_the_store_mix():
    """STORE_MIX is the one definition of the Full-only mix: the worker's mix with the new screens, names, meter, NAM Full and the
    IR/NAM filter (MNLFI) is that mix less the settings only the worker's builds carry; without the filter (MNLF) it is
    the Full-only mix less NAM_IR_FILTER."""
    b = build_floor2()
    assert set(b.STORE_MIX) - set(b.mix_env("MNLF")) == {"NAM_IR_FILTER"}
    assert set(b.STORE_MIX) - set(b.mix_env("MNLFI")) == set()
    mix_store = b.store_env()
    for mix in page_mixes():
        for k, v in b.mix_env(mix).items():
            if k in mix_store and k != "NAM_NAMES":
                assert v == mix_store[k], (mix, k)
    page_only = {"NAM_KERNEL", "NAM_MAX_BLOCKS", "NAM_DIAG", "NAM_TABLES_SDRAM", "NAM_STORE_CMD", "NAM_STORE_EMMC",
                 "METRONOME", "METRO_MIX", "BROWSE", "NAM_PC_VOLUME", *b.NAM_FEATURES}
    assert ({k: v for k, v in b.mix_env("MNLFI").items() if k not in page_only} == mix_store)
    assert ({k: v for k, v in b.mix_env("MNLF").items() if k not in page_only}
            == {k: v for k, v in mix_store.items() if k != "NAM_IR_FILTER"})
    w = worker_env("MNLFI")                           # the worker's own table: the same, less its own stages' variables
    assert {k: v for k, v in w.items() if k not in page_only | {"NAM_NAMES"}} ==         {k: v for k, v in mix_store.items() if k not in {"NAM_DSP_OPT", "NAM_NAMES"}}


def test_every_mix_has_the_powercab_volume():
    """The Powercab volume (NAM_PC_VOLUME=1) is in every build, with no box and no letter of its own: the worker's
    BASE_ENV and build_floor2.py --mix both set it for every mix, and it does nothing until a cab's source is set on the
    Floor (Global Settings > Unbound > Powercab; default Off)."""
    b = build_floor2()
    for mix in page_mixes():
        assert b.mix_env(mix)["NAM_PC_VOLUME"] == worker_env(mix)["NAM_PC_VOLUME"] == "1", mix
    page = (ROOT / "floor-web/index.html").read_text(encoding="utf-8")
    assert "<li><b>Powercab</b> (always there): " in page.split('class="opts')[0] and "Powercab" not in page.split('class="opts', 1)[1]
    assert "pcvol" not in page and "pcvol" not in WORKER.split("var TOGGLE_ENV")[1].split("};\n")[0]
    assert {"helix-floor/floor/powercab_vol.py", "helix-floor/floor/m4/powercab_vol.bin",
            "helix-floor/floor/m4/powercab_vol.json"} <= listed()
    assert not any("pcvol" in k or "Powercab" in k for k in re.findall(r"(\w+): ", WORKER.split("var TOGGLE_ENV")[1].split("};\n")[0]))


FULL_HAS_PEDAL = "NAM Full already includes NAM Pedal and Lite blocks: switch NAM Pedal and Lite blocks off."


def test_full_refuses_pedal():
    """NAM Full with NAM Pedal and Lite blocks: NAM Full already includes those blocks (fn1_arm_facts.FN_ALL_BLOCKS), so
    the worker refuses the pair before any work, with FULL_HAS_PEDAL (the page unticks the other box,
    test_page_full_unticks_pedal; this is the backstop), and so does build_floor2.py --mix, with the same text."""
    body = re.search(r"async function build\(stock, options\) \{\r?\n(.*?)\n\}", WORKER, re.S)[1]
    first = body.splitlines()[3].strip()                  # (after the tag's rule and the other models' two ways out)
    m = re.fullmatch(r'if \(options\.full && options\.pedal\) throw new Error\("([^"]+)"\);', first)
    assert m and m[1] == FULL_HAS_PEDAL, first
    b = build_floor2()
    for mix in ("PF", "SPMNF", "FP"):
        with pytest.raises(SystemExit, match="^" + re.escape(FULL_HAS_PEDAL) + "$"):
            b.mix_check(mix)
    with pytest.raises(SystemExit, match="meter"):
        b.mix_check("LF")
    for mix in ("V", "SNFIV", "FV"):                      # live look needs the meter too, as the page and the worker say
        with pytest.raises(SystemExit, match="^Live look needs the DSP meter and Focus View: switch both on too.$"):
            b.mix_check(mix)
    # (every live look mix fits beside the store, NAM Full's included: test_live_look_fits_with_the_store)
    for mix in ("MV", "PMNLCIV", "SPMNLCIV", "MNLFIV", "SMNLFIV", "VILNPMC", "PMNLV", "PMLV"):
        assert b.mix_check(mix) == "".join(c for c in b.MIX_LETTERS if c in mix)
    # (all fit: with the store the info module, the IR filter and the settings module are in the tables' hole,
    #  test_pmnli_fits; without it these end at most at Look A's header)
    for mix in ("PMLI", "SPMLI", "PMNL", "PMNI", "MNLI", "SMNLI", "PMNLCI", "SPMNLCI", "ILNPMC", "PMNIV"):
        assert b.mix_check(mix) == "".join(c for c in b.MIX_LETTERS if c in mix)
    assert b.mix_check("MLI") == "MLI" and b.mix_check("PMI") == "PMI" and b.mix_check("PML") == "PML"
    assert b.mix_check("FNMS") == "SMNF" and b.mix_check("") == "" and b.mix_check("CS") == "SC"
    for mix in ("CF", "MNLCFI", "FC"):                    # NAM Full has the store: no C with F
        with pytest.raises(SystemExit, match="^NAM Full already includes the NAM store"):
            b.mix_check(mix)
    for mix in ("PMNLI", "SPMNLI", "PMLIV", "SPMNLIV", "ILNPM"):   # without the store these do not fit Look A
        with pytest.raises(SystemExit, match="^" + re.escape(b.NEEDS_STORE) + "$"):
            b.mix_check(mix)
    assert b.NEEDS_STORE in WORKER
    for mix in ("KF", "SMNFH", "SMNLFIVUKOH"):            # NAM Full with what moves its addresses (full_classes.py)
        assert b.mix_check(mix) == "".join(c for c in b.MIX_LETTERS if c in mix)
    with pytest.raises(SystemExit, match="^SC Listen Output needs the hard gate"):
        b.mix_check("SPMNO")
    for mix in ("DL", "WV", "MD", "DW"):                  # Look A and live look need both; M is D and W together
        with pytest.raises(SystemExit):
            b.mix_check(mix)
    for mix in our_mixes():
        assert b.mix_check(mix) == mix == mix_of(options(mix)), mix


def test_page_full_unticks_pedal():
    """Ticking NAM Full unticks NAM Pedal and Lite blocks (NAM Full already includes them), and the other way round (as
    Look A ticks the meter)."""
    page = (ROOT / "floor-web/index.html").read_text(encoding="utf-8")
    assert 'fullOpt.addEventListener("change", function () { if (fullOpt.checked) pedalOpt.checked = false; });' in page
    assert 'pedalOpt.addEventListener("change", function () { if (pedalOpt.checked) { fullOpt.checked = false; setStore(); } });' in page


def test_page_says_full_includes_the_other_blocks():
    """The NAM Full option says it includes the NAM Pedal, NAM Lite 16 and NAM Lite 14 blocks, where it goes, and that beside it on
    path 1 one NAM A2 Lite, NAM Lite 16 or NAM Lite 14 block can sit and a NAM Pedal block can't be added (PRE's rules:
    fullnam_cost.PRE_LAYERS_BESIDE_FULL, PRE_DOC_FN6A's X); that a preset load can still put a NAM Pedal there, which
    then plays as a Lite (fn6a_island's note N5); the filter option names the Pedal's kind."""
    full = re.search(r'data-opt="full">.*?</label>', PAGE).group(0)
    for words in ("NAM Full (beta)", "includes the NAM Pedal, NAM Lite 16 and NAM Lite 14 blocks", "switches that option off",
                  "Put it on path 1, with path 2 empty and Preset Spillover off",
                  "One NAM A2 Lite, NAM Lite 16 or NAM Lite 14 block can sit beside it on path 1",
                  "A NAM Pedal block can't be added there", "no NAM block can be added to path 2 while it is there",
                  "If a preset loads a NAM Pedal beside it, delete the NAM Pedal", "can overload the DSP"):
        assert words in full, words
    filt = re.search(r'data-opt="filter">.*?</label>', PAGE).group(0)
    assert "each NAM block, Lite, Pedal or Full," in filt, filt


def test_page_lists_the_settings_on_the_floor():
    """The page names each setting by its page's title in Global Settings > Unbound, in the pages' order, before the options."""
    sys.path.insert(0, str(ROOT / "helix-floor/floor"))
    import importlib
    title = lambda m: importlib.import_module(m).SETTINGS_TITLE.split(" (")[0]
    want = [title(m) for m in ("interface_settings", "pictures_settings", "names_settings", "dsp_meter")] + ["IR/NAM Filter"] + \
        [title(m) for m in ("metro_settings", "browse_settings", "version_knob_settings", "powercab_vol")]
    items = re.search(r'<ul id="floorSettings">.*?</ul>', PAGE, re.S)[0]
    assert [t for x in re.findall(r"<li>(.*?)</li>", items) for t in re.findall(r"<b>([^<]+)</b>", x)] == want
    assert PAGE.index('id="floorSettings"') < PAGE.index('data-opt="splash"')
    assert "resets the stock ones to their defaults" in PAGE and "PICTURES.md" in PAGE


def test_page_script_uses_only_what_is_there():
    """Every element the page's script asks for is in the page."""
    script = PAGE.split('<script>', 1)[1]
    asked = set(re.findall(r'getElementById\("(\w+)"\)', script))
    assert asked and asked <= set(re.findall(r' id="([\w-]+)"', PAGE)), asked


def test_worker_refuses_what_needs_the_store_once():
    """Look A, NAM Pedal and Lite blocks, real-gear names (or live look) and the IR/NAM filter build together with the
    store (test_pmnli_fits); without it they do not fit, and the page says so (its note, Build held off: needsStore,
    build_floor2.needs_store) and the worker refuses them. Nothing else is held off: the worker refuses only that, P
    with F, and L or V without M. ready() is last among the toggles' listeners (after the boxes that tick others)."""
    page = (ROOT / "floor-web/index.html").read_text(encoding="utf-8")
    assert "clashNote" not in page and "function clash()" not in page and "can't be built" not in page
    b = build_floor2()
    note = re.search(r'<div class="status warnText noprint" id="storeNeeded" role="status" hidden>(.*?)</div>', page)[1]
    note = re.sub(r'<span data-models="Helix_LT Helix_Rack">.*?</span>', "", note)                  # (no store there yet)
    note = re.sub(r'<span data-models="Helix_Floor">(.*?)</span>', r"\1", note)
    assert note == b.NEEDS_STORE.replace("The new screens", "The new screens (Look A)"), note
    assert "function ready() { var n = needsStore(); document.getElementById(\"storeNeeded\").hidden = !n; " \
        "buildBtn.disabled = busy || n && unbound() || !model || nothing() || !tagOk() || !agree.checked;" in page
    # an LT or Rack with HX Unbound plays captures from User IR slots too: it gets the converter
    assert '<section id="s2" data-models="Helix_Floor Helix_LT Helix_Rack" data-unbound>' in page
    # a box ticked for another model's file and hidden for this one counts neither here nor in the build
    assert "function on(o) { return opt(o).checked && !opt(o).closest(\"[hidden]\"); }" in page
    assert '!on("store") && ["look", "pedal", "filter"].every(on) && ["names", "live"].some(on);' in page
    assert 'options[t.getAttribute("data-opt")] = on(t.getAttribute("data-opt"));' in page
    assert page.index('toggles.forEach(function (t) { t.addEventListener("change", ready); })') > \
        max(page.index('pedalOpt.addEventListener("change"'), page.index('fullOpt.addEventListener("change", setStore);'))
    assert "too many" not in WORKER and WORKER.count("throw new Error(\"The new screens, NAM Pedal") == 1
    assert not any(needs_store(m) for m in UPSTREAM_BUILDS)


def test_store_is_off_by_default():
    """The NAM store box is off by default: one constant (STORE_DEFAULT) holds that, so making it the default is a
    one-line change. Ticking NAM Full ticks it and locks it (ready(): NAM Full has the store), and the worker builds a
    NAM Full mix without C (build_floor2.py refuses C with F)."""
    assert re.findall(r"STORE_DEFAULT = (\w+);", PAGE) == ["false"] and PAGE.count("STORE_DEFAULT") == 2
    assert "var storeChoice = STORE_DEFAULT;" in PAGE and "function setStore() { storeOpt.checked = fullOpt.checked || storeChoice; }" in PAGE
    assert 'data-opt="store"><div><b>NAM store</b>' in PAGE
    store = re.search(r'data-opt="store">.*?</label>', PAGE)[0]
    assert "User IR slots" in store and "NAM Full includes it" in store, store
    assert 'fullOpt.addEventListener("change", setStore);' in PAGE
    assert "e.disabled = busy || (e === storeOpt && fullOpt.checked);" in PAGE
    assert "if (options.full) options = Object.assign({}, options, { store: false });" in WORKER


STORE_BOX_JS = r"""
function box(c) { var b = { checked: !!c, on: [] }; b.addEventListener = function (e, f) { b.on.push(f); }; return b; }
function click(b, v) { b.checked = v; b.on.forEach(function (f) { f(); }); }
var boxes = { store: box(), full: box(), pedal: box(true) };
var document = { querySelector: function (q) { return boxes[/data-opt="(\w+)"/.exec(q)[1]]; } };
var storeOpt = boxes.store, fullOpt = boxes.full, pedalOpt = boxes.pedal;
%s
var seen = [];
function look() { seen.push(storeOpt.checked); }
look();                                               // the default
click(fullOpt, true); look(); click(fullOpt, false); look();          // Full on, then off: back to the default
click(storeOpt, true); click(fullOpt, true); look(); click(fullOpt, false); look();   // the user's own tick is kept
click(storeOpt, false); click(fullOpt, true); click(pedalOpt, true); look();          // ticking Pedal unticks Full
console.log(JSON.stringify(seen));
"""


def test_store_box_goes_back_to_the_users_choice():
    """Ticking NAM Full ticks the NAM store box; unticking it (or ticking NAM Pedal, which unticks NAM Full) puts the box
    back to what the user had chosen, the default (off) until the user ticks it: the page's own lines, run by node."""
    page = (ROOT / "floor-web/index.html").read_text(encoding="utf-8")
    lines = [l for l in page.splitlines() if l.startswith(("var STORE_DEFAULT", "var storeChoice", "function setStore",
                                                           "storeOpt.addEventListener", "setStore();",
                                                           "fullOpt.addEventListener", "pedalOpt.addEventListener"))]
    assert len(lines) == 8, lines
    r = subprocess.run(["node", "-e", STORE_BOX_JS % "\n".join(lines)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [False, True, False, True, True, False], r.stdout


@pytest.mark.slow
@pytest.mark.firmware
def test_pmnli_fits(tmp_path):
    """Everything with Look A (P, M, N, L and I) builds with the store (C): the info
    module, the IR filter and the settings module are in the tables' hole (stage_store), so segment 1 ends with the
    screen mirror at 0x1008cbbc, 324 bytes below Look A's header at 0x1008cd00, and Look A is added."""
    stock = os.environ.get("HX_FLOOR_HXF")
    if not stock:
        pytest.skip("HX_FLOOR_HXF is not set")
    F = ROOT / "helix-floor/floor"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("NAM_", "LOOK_", "FN6", "METRO", "BROWSE"))}
    env.update(PYTHONUTF8="1", NAM_STAGE_DIR=str(tmp_path / "stage"))
    out = tmp_path / "x.hxf"
    r = subprocess.run([sys.executable, str(F / "build_floor2.py"), stock, "--mix", "PMNLCI", "-o", str(out)],
                       capture_output=True, text=True, timeout=900, cwd=F, env=env)
    assert r.returncode == 0 and out.is_file(), (r.returncode, r.stderr[-600:])
    assert "screen mirror: 1572 B at 0x1008c598" in r.stdout and "stage_look.py" in r.stdout, r.stdout[-2000:]
    assert "unbound info appended" not in r.stdout and "IR filter appended" not in r.stdout


@pytest.mark.slow
@pytest.mark.firmware
@pytest.mark.parametrize("mix", ["PMNLCIV", "SMNLFIV"])
def test_live_look_fits_with_the_store(tmp_path, mix):
    """Live look (V) beside the captures store and every NAM type, in the fullest mixes: without NAM Full (PMNLCIV: the
    store's modules, the info module, the IR filter and the settings module in the tables' hole) and with it (SMNLFIV).
    The block-look module and the tuner trails wrapper go in the seg0 cave (560 bytes left after them), the bridge port
    in the Entry 2 copy clear of the tables, the identify table says "blk", and Look A is added: nothing is dropped to
    make room."""
    stock = os.environ.get("HX_FLOOR_HXF")
    if not stock:
        pytest.skip("HX_FLOOR_HXF is not set")
    F = ROOT / "helix-floor/floor"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("NAM_", "LOOK_", "FN6", "METRO", "BROWSE"))}
    env.update(PYTHONUTF8="1", NAM_STAGE_DIR=str(tmp_path / "stage"))
    out = tmp_path / "x.hxf"
    r = subprocess.run([sys.executable, str(F / "build_floor2.py"), stock, "--mix", mix, "-o", str(out)],
                       capture_output=True, text=True, timeout=1800, cwd=F, env=env)
    log = r.stdout + (out.with_name(out.name + ".log").read_text(encoding="utf-8") if "F" in mix else "")
    assert r.returncode == 0 and out.is_file(), (r.returncode, r.stdout[-1500:], r.stderr[-600:])
    assert "block looks: 292 B at 0x1001fc48 (seg0 cave)" in log and "tuner trails wrapper at 0x1001fd6c (100 B, seg0 cave)" in log
    assert "cave 0x10011870..0x1001fdd0, 560 bytes left" in log
    assert "bridge port: 632 B at 0x28078000" in log
    last = re.search(r"\(12,2\) (0x[0-9a-f]+) \(SDRAM, the Entry 2 copy\)", log)      # the tables' last list: far below
    assert last and int(last[1], 16) < 0x28010000, last                               # the bridge port's region
    table = re.search(r"0x4f table \((\d+) B[^)]*\) ([0-9a-f]+)", log)
    assert table and "a3626c6b" in table[2] and int(table[1]) <= 256, table and table[0][:80]     # "blk" in feat
    assert "stage_look.py" in log and REFERENCE_OF(mix) == hashlib.md5(out.read_bytes()).hexdigest()


def REFERENCE_OF(mix):
    return dict(reference())[mix]


@pytest.mark.slow
@pytest.mark.firmware
@pytest.mark.parametrize("mix", ["", "M", "SPMNLV", "PMNLCIV", "MNLFI", "SMNLFIV"])
def test_powercab_volume_fits(tmp_path, mix):
    """The Powercab volume module beside everything else, in the plain mix and the fullest of each layout (without the store:
    M and SPMNLV; the lite store: PMNLCIV; NAM Full: MNLFI and the all-in-one): the module is in the tables' hole,
    right behind the settings module (with the store or NAM Full, below the info module), so it is never after segment 1 and no
    NAM type is dropped to make room. In the final image (after NAM Full's steps, Look A, the DSP rewrites, the metronome
    and browsing settings) the module's stock bytes are as it wants at every address it calls or reads, and the app callback
    literal points at the module."""
    stock = os.environ.get("HX_FLOOR_HXF")
    if not stock:
        pytest.skip("HX_FLOOR_HXF is not set")
    F = ROOT / "helix-floor/floor"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("NAM_", "LOOK_", "FN6", "METRO", "BROWSE"))}
    env.update(PYTHONUTF8="1", NAM_STAGE_DIR=str(tmp_path / "stage"))
    out = tmp_path / "x.hxf"
    r = subprocess.run([sys.executable, str(F / "build_floor2.py"), stock, "--mix", mix, "-o", str(out)],
                       capture_output=True, text=True, timeout=1800, cwd=F, env=env)
    log = r.stdout + (out.with_name(out.name + ".log").read_text(encoding="utf-8") if "F" in mix else "")
    assert r.returncode == 0 and out.is_file(), (r.returncode, r.stdout[-1500:], r.stderr[-600:])
    assert REFERENCE_OF(mix) == hashlib.md5(out.read_bytes()).hexdigest()
    live = json.loads(out.with_name(out.name + ".live.json").read_text(encoding="utf-8"))
    pv, settings_at = int(live["pcvol"], 16), int(live["settings"], 16)
    sys.path.insert(0, str(F))
    import powercab_vol  # noqa: E402
    import stage_main  # noqa: E402
    import stage_store  # noqa: E402
    code, syms = powercab_vol.load()
    assert f"Powercab volume: {len(code)} B at {pv:#x}" in log and "Powercab volume module appended after segment 1" not in log
    # in the hole: the module right behind the settings module (word aligned), and below the info module where that is
    # in the hole too (the store, NAM Full); else below the hole's end
    if set("CF") & set(mix):
        end = int(re.search(r"info module (0x[0-9a-f]+) \(" if "F" in mix else r"info (0x[0-9a-f]+)\.\.", log)[1], 16)
    else:
        end = int(re.search(r"cave hole 0x[0-9a-f]+\.\.(0x[0-9a-f]+)", log)[1], 16)
    sb = stage_main.pa.get_entry_swapped(stage_main.pa.load_l6ia_from_any(str(out))[0], 0)
    im = stage_main.Image(sb)
    assert stage_store.hole_start() <= settings_at < pv < pv + len(code) <= end and pv % 4 == 0, (settings_at, pv, end)
    assert im.rd(pv, 8) == code[:8] and im.rd(pv + syms["pv_cb"], 4) == code[syms["pv_cb"]:][:4]
    assert im.rd(powercab_vol.CB_LITERAL, 4) == ((pv + syms["pv_cb"]) | 1).to_bytes(4, "little")
    for va, want, what in powercab_vol.STOCK:                 # every other address the module calls or reads is stock
        if va != powercab_vol.CB_LITERAL:
            assert im.rd(va, len(want) // 2).hex() == want, f"{va:#x}: {what}"


def test_page_frees_the_full_worker():
    """After a NAM Full build (done or failed) the page ends its worker, so the build's Python heap (about 1.1 GB) is
    freed; the next build starts a new one."""
    assert "function free() { if (full) { worker.terminate(); worker = null; } }" in PAGE
    assert PAGE.count("free(); busy = false; ready();") == 2


def test_firmware_map_has_the_reference_table():
    """docs/firmware_map.json's builder_mixes (FIRMWARE_MAP.md's builder-mixes table) is the worker's REFERENCE table,
    in its order (the short list), with TESTED's marks."""
    m = json.loads((ROOT / "helix-floor/docs/firmware_map.json").read_text(encoding="utf-8"))
    tested = dict(reference("TESTED"))
    assert [(x["mix"], x["reference_md5"], x["tested_mark"]) for x in m["builder_mixes"]] ==         [(mix, md5, tested.get(mix) == md5) for mix, md5 in reference()]


def test_full_sources_apart():
    """FULL_SOURCES are not in SOURCES, and a build without NAM Full needs none of them: the import closure of
    SOURCES (top-level imports) stays in SOURCES; a SOURCES module imports a FULL_SOURCES module only inside a function
    that runs with NAM Full alone (LAZY; stage_main loads stage_full, stage_model / stage_kernel NAM_KERNEL's module, by
    importlib)."""
    base, full = listed(), listed("FULL_SOURCES")
    assert not base & full and full
    LAZY = {("helix-floor/floor/stage_model.py", "fn6a_island"),       # fn6a_model_checks: NAM_FN6A=1 only
            ("helix-floor/floor/stage_kernel.py", "fn6c_tone"),       # fn6c_line: NAM_FN6C=1 only
            ("helix-floor/floor/nam_afb.py", "nam_full_raw"),         # AFB's tables (NAM Full); the feed host
            ("helix-floor/floor/nam_afb.py", "nam_full_floor"),       # (build_host) uses none of them
            ("helix-floor/floor/fullnam_guard.py", "fullnam_route"),  # the metronome's stubs use its assembler only
            ("helix-floor/floor/fn1_arm_facts.py", "fn_profile")}
    lazy = set()
    for p in [p for p in base if p.endswith(".py")]:
        text = (ROOT / p).read_text(encoding="utf-8")
        for indent, imp, frm in re.findall(r"^([ \t]*)(?:import (\w+)|from (\w+) import)", text, re.M):
            name = imp or frm
            path = local_module(name)
            if path in full:
                assert indent, f"{p} imports {name} (FULL_SOURCES) at module level"
                lazy.add((p, name))
            elif path and name not in NOT_IN_BROWSER and not indent:
                assert path in base, f"{p} imports {name}: not in SOURCES"
    assert lazy == LAZY, lazy


def test_full_sources_have_every_script_the_build_runs():
    """build_floor2.py starts its stages by file name, which no import shows: each is among the files the browser fetches for a
    NAM Full build (test_phones_menu.py was not, 2026-12-29: no NAM Full build with Headphones Monitor worked on the page).
    Not in the browser: the personal pictures, and the tests that need capstone."""
    text = (ROOT / "helix-floor/floor/build_floor2.py").read_text(encoding="utf-8")
    runs = set(re.findall(r'bf\.run\(os\.path\.join\(HERE, "(\w+\.py)"\)', text))
    assert len(runs) > 15, runs
    missing = {r for r in runs if "helix-floor/floor/" + r not in all_listed()}
    assert missing == {"stage_art.py", "test_arm_guards.py", "test_ir_title.py", "test_key_title.py"}, missing


# ---- the worker itself, run by node against a stand-in Pyodide (tests/floor_worker_fake.js)

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed: the worker's own JS (the "
                                "lazy FULL_SOURCES, each mix's environment and scripts, the progress count) is NOT tested")


def fake(mixes):
    return fake_options([options(m) for m in mixes])


def fake_options(opts):
    r = subprocess.run(["node", str(ROOT / "tests/floor_worker_fake.js"), str(ROOT / "floor-web/floor-worker.js"),
                        json.dumps(opts)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@needs_node
def test_worker_full_has_the_store_and_refuses_what_needs_it():
    """NAM Full asked for with the store: the worker builds the NAM Full mix (no C) in its
    environment, the store's switches included. Without the store it refuses what fits only with it
    (build_floor2.NEEDS_STORE); with the store it builds it."""
    b = build_floor2()
    full = dict(options("MNLFI"), store=True)
    plain = options("SPMNLI")
    r = fake_options([full, plain, dict(plain, store=True)])
    env = {k: v for k, v in r[0]["env"].items() if k != "NAM_STAGE_DIR"}          # (NAM Full's stage files)
    assert r[0]["result"].get("mix") == "MNLFI" and env == worker_env("MNLFI"), r[0]["result"]
    assert dict(r[0]["env"])["NAM_STORE_CMD"] == "1"
    assert r[1]["result"] == {"error": b.NEEDS_STORE}, r[1]["result"]
    assert r[2]["result"].get("mix") == "SPMNLCI" and dict(r[2]["env"]) == worker_env("SPMNLCI"), r[2]["result"]


@needs_node
def test_off_list_mix_reports_none():
    """A mix off the short list (SPMNL, SPM; MNLF with NAM Full) builds through the same path as its nearest short-list
    mix (the same scripts, plus or minus the letters' own stages) and reports reference "none"; the page would then
    say the build was not checked (its own two builds are on the short list)."""
    short = short_list()
    assert not {"SPMNL", "SPM", "MNLF"} & set(short)
    r = fake(["SPMNLV", "SPMNL", "SPM", "MNLFI", "MNLF"])
    assert [b["result"]["reference"] for b in r] == ["differs", "none", "none", "differs", "none"], [b["result"] for b in r]
    name = lambda b: [Path(a[0]).name for a in b["runs"]]
    assert name(r[0]) == name(r[1]) and name(r[2]) == [n for n in name(r[1]) if n != "stage_look.py"]
    assert [a[:3] for a in r[3]["runs"]] == [a[:3] for a in r[4]["runs"]] and r[4]["runs"][0][3] == "MNLF"
    assert dict(r[1]["env"]) == worker_env("SPMNL") and dict(r[0]["env"]) == worker_env("SPMNLV")
    assert "This build was not checked against a reference build" in PAGE


@needs_node
def test_full_sources_fetched_only_for_full():
    """A build without NAM Full (the first one: the page load) fetches SOURCES and none of FULL_SOURCES; the first NAM
    Full build fetches FULL_SOURCES, and later builds never fetch them again."""
    base, full = {"../" + p for p in listed()}, {"../" + p for p in listed("FULL_SOURCES")}
    r = fake(["SPMN", "", "SMNF", "F", "SPMNL"])
    assert all("error" not in b["result"] for b in r), [b["result"] for b in r]
    assert base <= set(r[0]["fetched"]) and not full & set(r[0]["fetched"] + r[1]["fetched"])
    assert full <= set(r[2]["fetched"]) and len(r[2]["fetched"]) == len(set(r[2]["fetched"]))
    assert not full & set(r[3]["fetched"] + r[4]["fetched"])


@needs_node
def test_worker_runs_each_mix():
    """Every mix in one worker: the environment it sets is worker_env (its tables); a mix without F runs the stage
    sequence; a NAM Full mix runs build_floor2.py --mix <mix> (no worker stage: the CLI's own sequence, so it builds
    the REFERENCE file, faster DSP code included); the progress count is exact; nothing is left in /work. A short-list
    mix is compared with its reference (the stand-in's MD5 differs); any other reports "none" and builds the same way."""
    F = "helix-floor/floor/"
    mixes, short = page_mixes() + our_mixes(), short_list() + our_short_list()
    for mix, b in zip(mixes, fake(mixes)):
        assert b["result"].get("mix") == mix, (mix, b["result"])
        assert b["result"]["reference"] == ("differs" if mix in short else "none"), (mix, b["result"])
        assert b["result"]["live"], mix
        steps = [s for s, _ in b["progress"]]
        assert steps == list(range(1, len(steps) + 1)) and {n for _, n in b["progress"]} == {len(steps)}, b["progress"]
        env = dict(b["env"])
        u, late = "U" in mix, "B" not in mix                    # (late: the 3-Band Comp fix, no key block copies its blob)
        if u and "F" not in mix:
            assert b["runs"][-1] == ["helix-floor/models/usb_fix.py", "/work/out.hxf", "-o", "/work/fin.hxf"], mix
        if "F" in mix:
            assert env.pop("NAM_STAGE_DIR") == "/work/fn"
            assert b["runs"] == [[F + "build_floor2.py", "/work/stock.hxf", "--mix", mix, "-o", "/work/fn/out.hxf"]], mix
            assert len(steps) == 2
        else:
            names = [Path(a[0]).name for a in b["runs"]]
            assert names == ["hxf.py", "stage_slots2.py", "stage_model.py", "stage_kernel.py"] + \
                ["stage_3band_fix.py"] * (u and not late) + ["stage_hdrive_fix.py"] * u + \
                ["stage_sidechain.py"] * ("K" in mix) + ["stage_main.py"] + ["stage_phones_menu.py"] * ("H" in mix) + \
                ["l6ia_verify.py", "stage_dsp_opt.py"] + ["stage_splash.py"] * ("S" in mix) + \
                ["stage_look.py"] * ("L" in mix) + ["stage_metro.py", "stage_browse.py"] + \
                ["stage_3band_fix.py"] * (u and late) + \
                ["stage_sidechain.py"] * 2 * ("K" in mix) + ["floor_hxf.py"] + ["usb_fix.py"] * u, (mix, names)
            assert len(steps) == 10 + sum(c in mix for c in "SLH") + 2 * ("K" in mix) + 3 * u
        assert env == worker_env(mix), mix
        assert set(b["left"]) <= {"/work/names.csv"}, (mix, b["left"])
    assert sum(m not in short for m in mixes) == 194 + len(our_mixes()) - len(short)
    bad = fake(["SPMNF", "LF"])
    assert "NAM Pedal" in bad[0]["result"]["error"] and bad[0]["runs"] == [] and bad[0]["fetched"] == []
    assert "meter" in bad[1]["result"]["error"] and bad[1]["runs"] == []
    no = fake(["SPMNO", "SPMNB", "SPDNL", "WV"])
    assert [b["result"]["error"][:20] for b in no] == ["SC Listen Output nee", "More sidechain block",
                                                       "The new screens need",
                                                       "Live look needs the "] and not any(b["runs"] for b in no)


FIX = ["helix-floor/models/usb_fix.py", "/work/out.hxf", "-o", "/work/fin.hxf"]


@needs_node
def test_worker_adds_the_tag_last():
    """The build tag: on the finished file, after the fixes, with and without NAM Full; the reference is compared before
    it (a tagged SPMNU is still checked); in the file's name; a tag the unit can't take is refused before any work."""
    r = fake_options([dict(options("SPMNU"), tag="TAG1"), dict(options("SMNF"), tag="A b+1"), dict(options("SPMN"), tag="TOOLONGTAG"),
                      dict(options("SPMN"), tag="a/b"), dict(options("SPMN"), tag="")])
    assert r[0]["runs"][-2:] == [FIX, FIX + ["--no-stall", "--no-click", "--tag", "TAG1"]]
    assert r[0]["result"] == {"file": "Helix_Floor_v3.80.0_UNBOUND_SPMNU_TAG1.hxf", "mix": "SPMNU", "reference": "differs",
                              "live": True}
    assert r[1]["runs"][-1] == FIX + ["--no-stall", "--no-click", "--tag", "A b+1"] and len(r[1]["progress"]) == 3
    assert "A-b-1" in r[1]["result"]["file"]
    assert all("build tag" in b["result"]["error"] and not b["runs"] for b in r[2:4])
    assert r[4]["runs"][-1][0].endswith("floor_hxf.py")


@needs_node
def test_worker_other_models():
    """Helix LT and Rack without HX Unbound: the USB fixes and the tag on their stock file (its MD5 checked); the Floor's
    options do nothing there. Any other file is refused, HX Stomp, Stomp XL and HX Effects too (usb_fix.py itself takes them)."""
    md5s = dict(re.findall(r'"([0-9a-f]{32})": "(\w+)"', WORKER.split("var MODELS = {")[1].split("};")[0]))
    sys.path.insert(0, str(ROOT / "helix-floor/models"))
    import usb_fix
    assert md5s == {m["md5"]: name for name, m in usb_fix.MODELS.items() if name.startswith("Helix_")} and len(md5s) == 3
    lt = next(k for k, v in md5s.items() if v == "Helix_LT")
    rack = next(k for k, v in md5s.items() if v == "Helix_Rack")
    every = {o: True for o, _ in js_letters()}
    r = fake_options([dict(every, other=True, md5=lt, tag="LT1"), dict(other=True, md5=lt, tag="T"),
                      dict(other=True, fixes=True, md5=rack), dict(other=True, fixes=True, md5="f" * 32)] +
                     [dict(other=True, fixes=True, md5=m["md5"]) for n, m in usb_fix.MODELS.items() if n.startswith("HX_")])
    assert r[0]["runs"] == [FIX, FIX + ["--no-stall", "--no-click", "--tag", "LT1"]], r[0]
    assert r[0]["result"] == {"file": "Helix_LT_v3.80.0_USBFIX_LT1.hxf", "mix": None, "reference": "none", "live": False}
    assert r[1]["runs"] == [FIX + ["--no-stall", "--no-click", "--tag", "T"]]
    assert r[2]["result"]["file"] == "Helix_Rack_v3.80.0_USBFIX.hxf"
    assert len(r) == 7 and all("not Line 6" in b["result"]["error"] and not b["runs"] for b in r[3:])
    for b in r[:3]:
        steps = [s for s, _ in b["progress"]]
        assert steps == list(range(1, len(steps) + 1)) and {n for _, n in b["progress"]} == {len(steps)}, b["progress"]
        assert b["left"] == [], b["left"]


def test_page_knows_the_three_files():
    """The page tells the model by the file's SHA-256: the same three models as the worker's MD5s, each with its recovery."""
    page = (ROOT / "floor-web/index.html").read_text(encoding="utf-8")
    files = re.findall(r'"([0-9a-f]{64})": "(\w+)"', page)
    models = re.findall(r'"[0-9a-f]{32}": "(\w+)"', WORKER.split("var MODELS = {")[1].split("};")[0])
    assert sorted(m for _, m in files) == sorted(models) and len(set(h for h, _ in files)) == 3
    keys = re.search(r"var KEYS = \{(.*?)\};", page, re.S)[1]
    assert sorted(re.findall(r"(\w+): \"", keys)) == sorted(models)


# ---- firmware: the REFERENCE files, built from the browser's file set as the worker builds them

_DRIVER_BUILDS = r'''
import hashlib, json, os, re, sys
top, stock, plan = os.path.abspath(sys.argv[1]), sys.argv[2], json.loads(sys.argv[3])
src = open(sys.argv[4], encoding="utf-8").read()
body = re.search(r"var DRIVER = \[\r?\n(.*?)\r?\n\]\.join", src, re.S)[1]
driver = "\n".join(json.loads(x.strip().rstrip(",")) for x in body.splitlines())
g = {"__name__": "driver"}
exec(driver.replace("'/repo/'", repr(top + os.sep)).replace("'/repo'", repr(top)), g)
F, res = "helix-floor/floor/", {}
for item in plan:                                    # floor-worker.js build(), Python side
    mix, w, env = item["mix"], item["work"], item["env"]
    os.makedirs(w)
    g["setenv"](env)
    out = os.path.join(w, "out.hxf")
    if "F" in mix:
        g["run"]([F + "build_floor2.py", stock, "--mix", mix, "-o", out])
    else:
        cur, k = os.path.join(w, "s0.l6ia"), 0
        g["run"](["tools/hxf.py", "unpack", stock, cur])
        steps = [[s] for s in ("stage_slots2.py", "stage_model.py", "stage_kernel.py", "stage_main.py")] + ["verify",
                 ["stage_dsp_opt.py", F + "dsp_opt_floor.json"]] + [["stage_splash.py", F + "splash/unbound_boot.png"]] * ("S" in mix)
        for step in steps:
            if step == "verify":
                live = cur + ".live.json"
                assert "ALL OK" in g["run"](["tools/l6ia_verify.py", cur])
                continue
            k += 1
            nxt = os.path.join(w, f"s{k}.l6ia")
            g["run"]([F + step[0], cur, nxt, *step[1:]])
            cur = nxt
        if "L" in mix:
            k += 1
            nxt = os.path.join(w, f"s{k}.l6ia")
            g["run"]([F + "stage_look.py", "--l6ia", cur, nxt, "--live", live])
            cur = nxt
        if env["METRONOME"] == "1":                      # (always, in the worker)
            nxt = os.path.join(w, f"s{k + 1}.l6ia")
            g["run"]([F + "stage_metro.py", cur, nxt, "--live", live])
            cur = nxt
        if env["BROWSE"] == "1":                         # (likewise)
            nxt = os.path.join(w, f"s{k + 2}.l6ia")
            g["run"]([F + "stage_browse.py", cur, nxt])
            cur = nxt
        if env.get("NAM_3BAND_FIX") == "1":              # (with U)
            nxt = os.path.join(w, f"s{k + 3}.l6ia")
            g["run"]([F + "stage_3band_fix.py", cur, nxt])
            cur = nxt
        g["run"]([F + "floor_hxf.py", "pack", cur, out, "--donor", stock])
    res[mix] = hashlib.md5(open(out, "rb").read()).hexdigest()
print("MD5S " + json.dumps(res))
'''


def browser_builds(tmp_path, mixes, full, metronome="1", browse="1", extra=None):
    """Build mixes as the worker does (its DRIVER, one process, capstone None) in a tree holding only the files the
    browser fetches: SOURCES (+ FULL_SOURCES when full), the boot picture and the names. metronome "0", browse "0":
    without the metronome, without browsing settings (no page build); extra: more variables (NAM_AMP_LIST="0": without
    the NAM features, build_floor2.nam_features_off; no page build either). -> {mix: md5}."""
    stock = os.environ.get("HX_FLOOR_HXF")
    if not stock:
        pytest.skip("HX_FLOOR_HXF is not set")
    tree = tmp_path / "repo"
    for p in (all_listed() if full else listed()) | {SPLASH, NAMES_CSV}:
        (tree / p).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / p, tree / p)
    plan = []
    for mix in mixes:
        env = dict(worker_env(mix), METRONOME=metronome, BROWSE=browse, **(extra or {}))
        if "N" in mix:
            env["NAM_NAMES"] = str(ROOT / NAMES_CSV)         # (the worker's /work/names.csv: a copy of it)
        if "F" in mix:
            env["NAM_STAGE_DIR"] = str(tmp_path / f"stages_{mix}")
        plan.append(dict(mix=mix, env=env, work=str(tmp_path / f"w_{mix or 'none'}")))
    r = subprocess.run([sys.executable, "-c", _DRIVER_BUILDS, str(tree), stock, json.dumps(plan),
                        str(ROOT / "floor-web/floor-worker.js")], capture_output=True, text=True, timeout=3600,
                       env={**{k: v for k, v in os.environ.items() if not k.startswith(("NAM_", "LOOK_", "FN6", "METRO", "BROWSE"))},
                            "PYTHONUTF8": "1"})
    line = [x for x in r.stdout.splitlines() if x.startswith("MD5S ")]
    assert r.returncode == 0 and line, f"{r.stdout[-3000:]}\n{r.stderr[-3000:]}"
    return json.loads(line[-1][5:])


@pytest.mark.slow
@pytest.mark.firmware
@pytest.mark.parametrize("mix", ["F", "SMNLF", "MNLFI", "SMNLFIV", "SMNLFIVUKBOH5"])
def test_full_reference_mixes(tmp_path, mix):
    """The short list's NAM Full mixes (alone, with Look A, with the filter, the all-in-one) as the worker builds them
    from the files it fetches == their REFERENCE MD5s. One test per mix (each build in its own folder): pytest -n runs
    them side by side."""
    ref = dict(reference())
    got = browser_builds(tmp_path, [mix], full=True)
    assert got == {m: ref[m] for m in got} == {mix: ref[mix]}, got


@pytest.mark.slow
@pytest.mark.firmware
def test_page_store_mix_is_the_lite_release(tmp_path):
    """The worker's NAM Full build with the new screens, names, meter and the IR/NAM filter (MNLFI), built as the worker
    builds it (its environment and its fetched files only: the lite store's modules among them) but without the metronome
    browsing settings and the Powercab volume (METRONOME=0, BROWSE=0, NAM_PC_VOLUME=0) and without the NAM features (NAM_AMP_LIST=0, NAM_FULL_NOTE=0, and NAM_PATH_NOTE=0, the note on the stock's screens: all
    four, build_floor2.nam_features_off), is the release with Look A byte for byte: the lite release, test_fn_release's LITE_RELEASE_MD5 (that build: build_floor2.STORE_MIX,
    --full, stage_look.py; the Full-only fallback, NAM_FN_FULL_ONLY, is not a page build). So those are all the
    worker's MNLFI adds to that release (test_full_reference_mixes builds it)."""
    pinned = re.search(r'^LITE_RELEASE_MD5 = "([0-9a-f]{32})"', (ROOT / "helix-floor/floor/test_fn_release.py").read_text(
        encoding="utf-8"), re.M)[1]
    assert dict(reference())["MNLFI"] != pinned
    got = browser_builds(tmp_path, ["MNLFI"], full=True, metronome="0", browse="0",
                         extra={"NAM_AMP_LIST": "0", "NAM_FULL_NOTE": "0", "NAM_PATH_NOTE": "0", "NAM_PC_VOLUME": "0"})
    assert got == {"MNLFI": pinned}, (got, pinned)


@pytest.mark.slow
@pytest.mark.firmware
def test_reference_without_full_sources(tmp_path):
    """The short list's mixes without NAM Full build their REFERENCE file from SOURCES alone (no FULL_SOURCES in the
    tree): the lite store alone and with NAM Pedal, the fullest store layout (PMNLCIV), the meter alone,
    SPMN, the filter without a store and the fullest build without one (SPMNLV)."""
    ref = dict(reference())
    got = browser_builds(tmp_path, [m for m in short_list() if "F" not in m], full=False)
    assert got == {m: ref[m] for m in got} and len(got) == 8, got


def test_page_says_where_captures_play_from():
    """With the store (C; NAM Full has it) the NAM blocks play only captures in the Floor's NAM store, never User IR slots;
    without it they play captures from User IR slots, as before. The page says so before the options (the store note): off
    unless switched on, NAM Full switches it on; with it captures go on with HX Edit Unbound (Put on Floor), and captures still
    in User IR slots are silent until its Lite migration has moved them. The options, the converter (its .wav files are for a
    build without the NAM store) and the printed slot list say the same. The editor by its feature, with no version number."""
    page = PAGE
    note = re.search(r'<div class="warn" id="storeNote">.*?</div>', page, re.S).group(0)
    assert page.index('id="storeNote"') < page.index('<div class="opts noprint"'), "the note before the options"
    for words in ("off here unless you switch it on", "NAM Full switches it on", "play captures from User IR slots: convert",
                  "NAM A2 Lite, NAM Pedal and NAM Lite 16 / 14", "play only from the Floor's NAM store", "Put on Floor",
                  "Get HX Edit Unbound with NAM store support before you install", "silent until HX Edit Unbound has moved them",
                  "Lite migration: Review, then Move", "Nothing is deleted"):
        assert words in note, (words, note)
    assert "Every build" not in note and "no IR-slot option" not in note, note
    pedal = re.search(r'data-opt="pedal" checked>.*?</label>', page).group(0)
    assert "NAM store" in pedal, pedal
    full = re.search(r'data-opt="full">.*?</label>', page).group(0)
    assert "NAM store" in full and "User IR" not in full, full
    filt = re.search(r'data-opt="filter">.*?</label>', page).group(0)
    assert "NAM store" in filt and "NAM Full" not in filt, filt
    conv = page.split('<section id="s2"', 1)[1].split("</section>", 1)[0]
    assert "Only for a build without the NAM store." in conv and "Put on Floor" in conv and "NAM store" in conv, conv[:600]
    assert not re.search(r"\b(January|February|20\d\d)\b", page.split("<script", 1)[0]), "no release date"
    assert "Without NAM Full" not in page and "builds without NAM Full" not in page and "PC build" not in page
    assert "<h2>NAM captures by User IR slot (for a build without the NAM store)</h2>" in page
    assert not re.search(r"upstream's builder|port's builder|savedadodo\.github\.io", page), "no hosted IR-slot builder"
    assert not re.search(r"HX Edit Unbound v?\d|wip/|unbound-lite", page), "the editor by feature only"
