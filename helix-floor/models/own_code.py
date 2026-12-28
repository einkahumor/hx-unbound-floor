"""For the tests on a model (build_model.py --run): code that a test compiles is linked for the Floor's addresses. Where it is a module
that the builder carries (floor/m4/*.bin), the test gets it as the model's build has it. Any other code would jump to the Floor's
addresses and say nothing about the model, so those tests are skipped."""
import functools
import glob
import os


def install(table, m4, raw_open, skip):
    import browse
    import browse_prebuilt
    import look_boot
    import look_panel
    kept = {}
    for path in sorted(glob.glob(os.path.join(m4, "*.bin"))):
        with raw_open(path, "rb") as f:
            data = f.read()
        kept[data.rstrip(b"\0")] = (os.path.basename(path), data)

    def own(code):
        name, data = kept.get(bytes(code).rstrip(b"\0"), (None, b""))
        if not name:
            skip("this test compiles code for the Floor")
            return code
        ready = table.module(name, data, False)
        return ready if len(ready) > len(data) else ready[:len(code)]        # (longer: detours behind its end, see exchange())
    module, boot, panel = browse.compiled, look_boot.compile_, look_panel.compiled

    @functools.wraps(module)
    def browsing(parts=browse.ALL_PARTS, at=browse.BASE, defs=(), names=()):
        """The module as a whole: its settings' addresses go in as compiler flags, so its bytes are never the Floor's."""
        if (tuple(parts), at, tuple(defs)) != (tuple(browse.ALL_PARTS), browse.BASE, ()):
            skip("this test compiles code for the Floor")
        look_boot.compile_ = boot
        try:
            code, syms = module(parts, at, defs, names)              # (where the symbols are that the test asks for)
        finally:
            look_boot.compile_ = compile_
        ready, places = browse_prebuilt.module()
        assert {k: syms[k] for k in places if k in syms} == {k: v for k, v in places.items() if k in syms}, "the compile lies elsewhere"
        return ready, syms

    @functools.wraps(boot)
    def compile_(*a, **k):
        code, syms = boot(*a, **k)
        return own(code), syms

    @functools.wraps(panel)
    def compiled(*a, **k):
        code, far = panel(*a, **k)
        return own(code), own(far)
    browse.compiled, look_boot.compile_, look_panel.compiled = browsing, compile_, compiled
