// floor-worker.js - the HX Unbound build (helix-floor/floor/build_floor2.py's stages) in the browser.
// Pyodide runs the repository's own Python on the user's stock Helix Floor 3.80.0 file, without the SHARC simulator check
// (minutes here), then compares the result's MD5 with the same mix built on a PC.
// The other models (MODELS) get the last step only: the USB fixes and the build tag (helix-floor/models/usb_fix.py), on
// their stock file or, for HX Stomp and XL, on the file web/firmware-worker.js made from it (NAM A2 Lite).
//
// In:  { stock: ArrayBuffer, options: { splash, pedal, meter, focus, names, look, store, full, filter, live, usb, key, keyout,
//        phones, input, tag: "" }, made: undefined | the model's name (the file is a build the page just made, not a stock file) }
// Out: { type: "progress", step, of, text } | { type: "log", text }
//      { type: "done", file, bytes: ArrayBuffer, md5, mix, reference, tested, live } | { type: "error", text }
//      live: the developer file (<file>.live.json, as build_floor2.py writes it) for helix-floor/floor/auto's live tools, or null
//      reference: "match" | "differs" | "none" (the mix is not on REFERENCE's short list: not checked against a PC
//      build), looked up before the tag goes in; tested: the mix has run on a Floor
"use strict";

var PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";
var STOCK_MD5 = "805caa03e8a30fd6ff7892f32ed5a9f4";   // Helix_Floor_v3.80.0_0x7d01f5efb.hxf
var MODELS = {           // the stock 3.80.0 files (models/usb_fix.py MODELS): MD5 -> model
  "805caa03e8a30fd6ff7892f32ed5a9f4": "Helix_Floor",
  "7505704bd858864e38147e776b3cb7b2": "Helix_LT",
  "4ef2fdf2e5a45e80ccf3ccdf23cf017d": "Helix_Rack",
  "a2cd8f4ae56f49415380270ebc484bf1": "HX_Stomp",
  "329e3a26d60d3de1988b6785fa833ee1": "HX_Stomp_XL",
  "7c2ebdf1bffb6bcc5f89dda97f91e40c": "HX_Effects",
};
var NAMES_CSV = "helix-floor/names/real_names.csv";
var SPLASH = "helix-floor/floor/splash/unbound_boot.png";

// A mix is a letter per toggle that is on: S boot screen, P NAM Pedal + NAM Lite 16 / 14, M DSP meter and Focus View (D the
// meter alone, W Focus View alone),
// N real-gear names (both sets; the Floor's setting chooses), L the new screens (Look A, helix-floor/floor/stage_look.py; needs M), C the NAM capture store
// (helix-floor/floor/stage_store.py; without it the NAM blocks play captures from User IR slots), F NAM Full (not
// with P; it includes the store, so a NAM Full mix has no C), I the IR/NAM filter (helix-floor/floor/ir_filter.py), V live look, a preview (the bridge port 0x03F1 with its reply
// lock, bridge_port.py, and per-block looks, block_look.py; needs M), U the fixes of Line 6's own faults: the USB stall and
// click (models/usb_fix.py, on the finished file), the stereo 3-Band Comp (stage_3band_fix.py) and the stereo Horizon Drive
// (stage_hdrive_fix.py), K Hard Gate with a sidechain (stage_sidechain.py), O SC Listen Output (key_listen_settings.py; needs K),
// H Headphones Monitor + Return 3/4 (stage_phones_menu.py), 5 the expression pedal over USB (screen_mirror.py PEDAL).
// (P builds the extra NAM blocks together: the layer code is laid out for the pedal kernel.)
// REFERENCE holds a short list of mixes (helix-floor/scripts/builder_references.py REFERENCE_MIXES says why these):
// the page builds every mix, and a build of a mix not on it reports reference "none" (not checked against a PC build).
var REFERENCE = {        // mix -> MD5 of its PC build (build_floor2.py <stock> --mix <mix>): builder_references.py writes it
  "": "492322061319d1ef7fdcae7d01274f33",
  "M": "b0644b8d23e1db662e78784e013f35a8",
  "SPMN": "5d685ffb5fb478384e3025a24ff5d62e",
  "C": "a89b6c3a6dbe767a04c0adac5875e071",
  "SPMC": "7e3f54af26d099f1e5406c5a28f040b3",
  "F": "485469f86e4b83cbda0f87c7b6843853",
  "SMNLF": "ab84724663a69ad5987ce0d9231174f3",
  "SPMLI": "c21683bf0ca48ffc7449ac6456de7d58",
  "MNLFI": "924abd07035499c50cfbe379f30f6e82",
  "SPMNLV": "a31f2ecd2c8985ad7c68b11fb24ff80e",
  "PMNLCIV": "54a003d8f83f21fce9bb9c3eacb0cd2e",
  "SMNLFIV": "5da91b82b2cd13a7bf323abad4402810",
  "SPMNU": "5b87fc3dbebc9aa6091d4828c9f6b3d2",
  "SPMNUK": "7ffd8c7471e7e63b2fce4585b69b4a97",
  "SPMNUH": "eed214dc4870875c9cb1c60e254e7627",
  "SPMNUKOH": "72e48d785e535fa6934a846ff41cb660",
  "SPDNUKOH": "38df2f170efe1707c4e12a0b274ed4e6",
  "SPWNUKOH": "fdc486ac8b2570ddd7c19ea805b5af3a",
  "SPMNLCIVUKOH": "1970a72c395f849f98f255f9fbf1c33e",
  "SMNLFIVU": "a67028481cc6d9ce54f6ffe5d42eca08",
  "SPMNLCIVUKOH5": "ff7d874b9e4cff680d473fe812b52919",
  "SMNLFIVU5": "71f5398af86caea6baf006702b139b8d",
  "SPMNUKB": "2eb4625d25e613c62d3a987fe214c6ad",
  "SPMNLCIVUKBOH5": "418f8130dd2644a19683e9b738ac73f2",
  "SMNLFIVUKBOH5": "54bcd944d64226bd1eb08adfa284775e",
  "SPMNUKBOH": "759f172df4351a993d0349fad649698a",
  "SMNLFIVUKBOH": "26377342e6f6708f58bf332ae24082c2",
};
var TESTED = {          // mix -> MD5 of the build that was run on a Helix Floor (short-list mixes only), before the tag
  // (the 3-Band Comp fix changed every mix; SPMN (cf799a52...) and SPMNU (126cfb46...) ran on a Floor without it)
  // (the IR/NAM filter's fix changed every mix with I: ALL6, 53df0de6..., ran on 2026-12-27 without it)
  // (NAM Full's limit of 122,000 cycles changed every mix with F: SMNLFIVUKBOH5, 499f27ee..., ran as NFU6 on 2026-12-28 without it, and as
  // NFD2 with it and a test aid)
};
// The same for the Helix LT and Rack (models/build_model.py): not one of them has run on a unit yet.
var MODEL_REFERENCE = {
  Helix_LT: {
    "none": "9154784f95923cc74cc5a371e080b505",
    "U": "261a40c7aac0815ff6e5b58abcb731ba",
    "SPMNU": "541108bde01fd89e2f469e48d9f18b44",
    "SPMNLU": "345dcc9684abb2ceedb5edbec2754472",
    "SPMNLVU": "62b71397845eb4228066e64d1c3b8a0b",
    "SPMNUKBO": "265c62d97b4975ef325164d271ce968f",
    "SMNLVUKBO": "b660ae382213d06feb37a0665a68cbba",
  },
  Helix_Rack: {
    "none": "cc00676ea736fa45afe5f8c2feec6173",
    "U": "eed4cb8183d5cc66fda8af73c2f84374",
    "SPMNU": "8f407ef7614123a29a378220b0380357",
    "SPMNUKBO": "fece50f2dbeb3de2450a0bba54fa4df1",
    "SPMNIUKBOH5": "81a4754cd81faf0c367e7f8fd12f9966",
    "SPMNUKBOH": "f5154a2f1ce034f3e4cee2a4834fdb50",
  },
};
// The fingerprint of what the builds read (SOURCES, FULL_SOURCES, NAMES_CSV, SPLASH, BASE_ENV, TOGGLE_ENV; build_floor2.py)
// when REFERENCE was made.
// tests/test_floor_web_build.py fails when they change: rebuild the table with helix-floor/scripts/builder_references.py
// <stock .hxf> (the short list: about 5 minutes).
var INPUTS_SHA256 = "5664557614d0f4f894bd262c01f0eac6bed5c4f7e332373f7fe838b87c3772d1";

// Every build: the faster two-NAM kernel layout, the DSP rewrites, the editor's screen mirror, the stopped-clock fix,
// the model tables in SDRAM, the metronome (helix-floor/floor/stage_metro.py; Off until it is switched on in Global
// Settings > Unbound: Metronome), browsing settings (stage_browse.py; Default until changed in Global Settings >
// Unbound: Browsing) and the Powercab volume (powercab_vol.py; Off until a cab's source is set in Global Settings >
// Unbound: Powercab). The store (C) puts the captures store in the cave hole the tables leave
// (helix-floor/floor/stage_store.py) as the lite store's release (build_floor2.py store_mix_env: the Lite kinds, the
// store's title, the Lite kernels on the pool, the release profile), so the NAM A2 Lite, NAM Pedal and NAM Lite 16 / 14
// blocks play their captures from the store; without it they play them from User IR slots.
// (NAM Full: its own kernel and models replace the layout's, it has the store (build_floor2.py --mix's own) and --full
// sets its own profile: FULL_DROPS; build_floor2.py --mix adds the DSP rewrites.)
var BASE_ENV = {
  NAM_KERNEL: "nam_floor5", NAM_MAX_BLOCKS: "16", NAM_DIAG: "1",      // NAM_DIAG: no simulator check
  NAM_PAIR: "1", NAM_NOSENT: "1", NAM_LB_B0: "2", NAM_DSP_COST: "3250",
  NAM_SCREEN_MIRROR: "1", NAM_CLK_STOP: "1", NAM_TUNER_TRAILS: "1",
  NAM_TABLES_SDRAM: "1",
  METRONOME: "1",
  BROWSE: "1",
  NAM_PC_VOLUME: "1",
};
var TOGGLE_ENV = {
  pedal: { NAM_PEDAL: "1", NAM_LAYERS: "1" },        // NAM Pedal, NAM Lite 16 and NAM Lite 14
  meter: { NAM_DSP_METER: "1" },
  focus: { NAM_DSP_METER: "1", NAM_FOCUS_VIEW: "1", NAM_EMMC_ART: "1" },   // (its code is in the meter's module)
  focusOnly: { NAM_METER_HIDDEN: "1" },              // Focus View without the meter: the bars stay off
  names: { NAM_NAMES: "/work/names.csv" },
  store: { NAM_STORE_CMD: "1", NAM_STORE_EMMC: "1",  // the NAM capture store (NAM Full has it too)
           NAM_STORE_LITE: "1", NAM_STORE_TITLE: "1", NAM_LITE_POOL: "1", NAM_RELEASE: "1" },
  full: {},                                          // NAM Full (build_floor2.py --mix: its --full image)
  filter: { NAM_IR_FILTER: "1" },                    // IR/NAM filter: knob 1 of IR and NAM blocks keeps to slots of their kind
  live: { NAM_BRIDGE_PORT: "1", NAM_BLOCK_LOOK: "1" },  // live look: HX Edit Unbound's tools beside HX Edit, per-block looks
  key: { NAM_SIDECHAIN: "1", NAM_KEY_FILTERS: "1", NAM_KEY_LISTEN: "1", NAM_KEY_STEREO: "1", NAM_KEY_TITLE: "1",
         NAM_KEY_PAIRS: "1", NAM_KEY_CUT_OFF: "1",     // (the 14-item list of inputs with stereo ones; the cuts really off at Off)
         NAM_KEY_SC_NAMES: "1" },                      // ("Sidechain" / "SC" on the screen)
  keymore: { NAM_KEY_NOISE: "1", NAM_KEY_COMP: "1", NAM_KEY_SWELL: "1", NAM_KEY_HORIZON: "1", NAM_KEY_ENVF: "1",
             NAM_KEY_ROCHESTER: "1", NAM_KEY_KINKY: "1", NAM_KEY_STUDIO: "1", NAM_KEY_SQUEEZE: "1", NAM_KEY_3BAND: "1",
             NAM_KEY_OPTO: "1", NAM_KEY_TRANSIENT: "1", NAM_KEY_DELAY: "1", NAM_KEY_FLANGER: "1", NAM_KEY_SWELL_DELAY: "1",
             NAM_KEY_NEW_IDS: "1", NAM_KEY_NEW_DEFAULTS: "1", NAM_KEY_NEW_IDS_ALL: "1",      // block numbers of their own (more_ids.py)
             NAM_DB_PACK: "1" },                     // the other sidechain blocks; the model database packed to make room for them
  keyout: { NAM_KEY_LISTEN_OUT: "1" },               // SC Listen Output (Global Settings > Ins/Outs, page 3)
  phones: { NAM_PHONES_MENU: "1" },                  // Headphones Monitor + Return 3/4 (never the Digital In: NAM_PHONES_DIGITAL)
  fixes: { NAM_3BAND_FIX: "1", NAM_HDRIVE_FIX: "1" },  // Line 6's own faults, U (with the USB fixes, on the finished file: finish)
  input: { NAM_INPUT_EXT: "1" },                     // an expression pedal over USB, for tests (screen_mirror.py PEDAL)
};
var FULL_DROPS = ["NAM_PAIR", "NAM_NOSENT", "NAM_LB_B0", "NAM_DSP_COST",            // (build_floor2.py MIX_FULL_DROPS)
                  "NAM_STORE_LITE", "NAM_STORE_TITLE", "NAM_LITE_POOL", "NAM_RELEASE"];  // (its store_mix_env: not with F)
// The NAM features, on in every mix that can carry them (build_floor2.py NAM_FEATURES, nam_features): the NAM amp list,
// "Used by NAM Full", NAM in violet and the version knob. They need NAM Full and the new screens (Look A).
var NAM_FEATURES = {
  NAM_AMP_LIST: "1", NAM_FULL_NOTE: "1", NAM_VIOLET: "1", NAM_VERSION_KNOB: "1",
};
function namFeatures(o) { return !!(o.full && o.look); }

// What the build reads, relative to the repository root (the page sits in floor-web/).
var SOURCES = [
  "helix-floor/floor/upstream.py",
  "helix-floor/floor/arm_guards.py",
  "helix-floor/floor/ir_title.py",
  "helix-floor/floor/title_row.py",                    // the title row of a NAM block: every build
  "helix-floor/floor/m4/title_row.bin",
  "helix-floor/floor/m4/title_row.json",
  "helix-floor/floor/m4/title_art.bin",
  "helix-floor/floor/nam_title_art.py",
  "helix-floor/floor/screen_mirror.py",
  "helix-floor/floor/dsp_meter.py",
  "helix-floor/floor/focus_emmc.py",
  "helix-floor/floor/io_art.py",
  "helix-floor/floor/block_look.py",
  "helix-floor/floor/bridge_port.py",
  "helix-floor/floor/clk_stop.py",
  "helix-floor/floor/tuner_trails.py",
  "helix-floor/floor/ir_filter.py",
  "helix-floor/floor/settings.py",
  "helix-floor/floor/look_settings.py",
  "helix-floor/floor/interface_settings.py",
  "helix-floor/floor/pictures_settings.py",
  "helix-floor/floor/names_settings.py",
  "helix-floor/floor/model_names.py",                  // both sets of model names (the mixes with N)
  "helix-floor/floor/m4/names.bin",
  "helix-floor/floor/m4/names.json",
  "helix-floor/floor/version_knob_settings.py",
  "helix-floor/floor/metro_settings.py",
  "helix-floor/floor/stage_metro.py",                // the metronome (every build)
  "helix-floor/floor/metronome.py",
  "helix-floor/floor/metro_prebuilt.py",
  "helix-floor/floor/metro_bank.py",
  "helix-floor/floor/m0_click.py",
  "helix-floor/floor/powercab_vol.py",               // the Powercab volume (every build)
  "helix-floor/floor/browse_settings.py",
  "helix-floor/floor/stage_browse.py",               // browsing settings (every build)
  "helix-floor/floor/stage_3band_fix.py",            // the stock stereo 3-Band Comp and Horizon Drive (U)
  "helix-floor/floor/stage_hdrive_fix.py",
  "helix-floor/floor/browse.py",
  "helix-floor/floor/browse_prebuilt.py",
  "helix-floor/floor/fullnam_guard.py",              // (its small assembler makes the metronome's boot stub)
  "helix-floor/floor/fn1_arm_facts.py",
  "helix-floor/floor/fn1_layout.py",
  "helix-floor/floor/partition_guard.py",
  "helix-floor/floor/spec555.py",
  "helix-floor/floor/unbound_info.py",
  "helix-floor/floor/floor_hxf.py",
  "helix-floor/floor/nam_floor.py",
  "helix-floor/floor/nam_floor2.py",
  "helix-floor/floor/nam_floor3.py",
  "helix-floor/floor/nam_floor5.py",
  "helix-floor/floor/nam_pedal.py",
  "helix-floor/floor/nam_cost.py",
  "helix-floor/floor/stage_slots.py",
  "helix-floor/floor/stage_slots2.py",
  "helix-floor/floor/stage_model.py",
  "helix-floor/floor/stage_kernel.py",
  "helix-floor/floor/stage_main.py",
  "helix-floor/floor/stage_sidechain.py",
  "helix-floor/floor/key_listen.py",
  "helix-floor/floor/key_listen_arm.py",
  "helix-floor/floor/listen_table_arm.py",
  "helix-floor/floor/more_ids.py",
  "helix-floor/floor/key_words.py",
  "helix-floor/floor/save_guard_arm.py",
  "helix-floor/floor/load_guard_arm.py",
  "helix-floor/floor/flow_guard_arm.py",
  "helix-floor/floor/clip_guard_arm.py",
  "helix-floor/floor/excl_guard_arm.py",
  "helix-floor/floor/notify_guard_arm.py",
  "helix-floor/floor/assign_guard_arm.py",
  "helix-floor/floor/clear_listen_arm.py",
  "helix-floor/floor/listen_warn_arm.py",
  "helix-floor/floor/key_listen_out.py",
  "helix-floor/floor/key_listen_settings.py",
  "helix-floor/floor/listen_store_arm.py",
  "helix-floor/floor/key_title_arm.py",
  "helix-floor/floor/input_tap.py",
  "helix-floor/floor/key_tap.py",
  "helix-floor/floor/db_pack.py",
  "helix-floor/floor/graph_lib.py",
  "helix-floor/floor/model_blob.py",
  "helix-floor/floor/stage_phones_menu.py",          // Headphones Monitor
  "helix-floor/floor/stage_phones_ret34b.py",
  "helix-floor/floor/phones_menu_arm.py",
  "helix-floor/models/usb_fix.py",                   // the USB fixes and the tag, on the finished file (every model)
  "helix-floor/floor/build_probe.py",
  "helix-floor/floor/stage_dsp_opt.py",
  "helix-floor/floor/dsp_opt_port.py",
  "helix-floor/floor/dsp_opt_floor.json",
  "helix-floor/floor/stage_splash.py",
  "helix-floor/floor/stage_build_tag.py",     // the build tag (build_floor2.py --tag)
  "helix-floor/floor/build_floor.py",
  "helix-floor/floor/fn_run.py",
  "helix-floor/floor/build_staged.py",
  "helix-floor/floor/build_test2b.py",
  "helix-floor/floor/build_test2c.py",
  "helix-floor/floor/m4/floor_dsp_meter.bin",
  "helix-floor/floor/m4/floor_dsp_meter.json",
  "helix-floor/floor/m4/floor_mirror.bin",
  "helix-floor/floor/m4/floor_mirror.json",
  "helix-floor/floor/m4/floor_mirror_pedal.bin",     // (NAM_INPUT_EXT's variant)
  "helix-floor/floor/m4/floor_mirror_pedal.json",
  "helix-floor/floor/m4/focus_emmc.bin",
  "helix-floor/floor/m4/io_art.bin",
  "helix-floor/floor/m4/block_look.bin",
  "helix-floor/floor/m4/block_look.json",
  "helix-floor/floor/m4/bridge_port.bin",
  "helix-floor/floor/m4/bridge_port.json",
  "helix-floor/floor/m4/ir_filter.bin",
  "helix-floor/floor/m4/ir_filter.json",
  "helix-floor/floor/m4/ir_filter_lite.bin",         // (NAM_STORE_LITE's variant: every store build)
  "helix-floor/floor/m4/ir_filter_lite.json",
  "helix-floor/floor/m4/ir_filter.s",                // (ir_filter.check_store_constants: the store equates the filter reads)
  "helix-floor/floor/m4/settings.bin",
  "helix-floor/floor/m4/settings.json",
  "helix-floor/floor/m4/powercab_vol.bin",
  "helix-floor/floor/m4/powercab_vol.json",
  "helix-floor/floor/m4/unbound_info.bin",
  "helix-floor/floor/m4/unbound_info.json",
  "helix-floor/floor/stage_store.py",          // the captures store without NAM Full (stage_main loads it)
  "helix-floor/floor/nam_store.py",
  "helix-floor/floor/fn_hole.py",
  "helix-floor/floor/nam_afb.py",                    // the feed host (nam_afb.build_host)
  "helix-floor/floor/nam_title.py",                  // the store's title
  "helix-floor/floor/m4/nam_store_cmd.bin",
  "helix-floor/floor/m4/nam_store_cmd.json",
  "helix-floor/floor/m4/nam_store_emmc.bin",
  "helix-floor/floor/m4/nam_store_emmc.json",
  "helix-floor/floor/m4/nam_store_cmd_lite.bin",     // (NAM_STORE_LITE's variants: every store build)
  "helix-floor/floor/m4/nam_store_cmd_lite.json",
  "helix-floor/floor/m4/nam_store_emmc_lite.bin",
  "helix-floor/floor/m4/nam_store_emmc_lite.json",
  "helix-floor/floor/m4/nam_title_lite.bin",
  "helix-floor/floor/m4/nam_title_lite.json",
  "helix-floor/floor/m4/nam_afb_host.bin",
  "helix-floor/floor/m4/nam_afb_host.json",
  "helix-floor/floor/m4/nam_afb_host_debug.bin",     // (its debug twin: a PC --mix build only; nam_afb lists both)
  "helix-floor/floor/m4/nam_afb_host_debug.json",
  "helix-floor/floor/m4/nam_afb.s",                  // (nam_afb.sb_check reads its SB_* equates at build time)
  "helix-floor/floor/m4/unbound_info_fn6c.bin",
  "helix-floor/floor/m4/unbound_info_fn6c.json",
  "helix-floor/floor/m4/unbound_info_set.bin",
  "helix-floor/floor/m4/unbound_info_set.json",
  "helix-floor/floor/m4/unbound_info_fn6c_set.bin",
  "helix-floor/floor/m4/unbound_info_fn6c_set.json",
  "helix-floor/floor/stage_look.py",            // Look A: its parts compiled ahead of time (m4/look_a.json lists them)
  "helix-floor/floor/look_layout.py",
  "helix-floor/floor/m4/look_a.json",
  "helix-floor/floor/m4/look_header.bin",
  "helix-floor/floor/m4/look_font.bin",
  "helix-floor/floor/m4/look_panel.bin",
  "helix-floor/floor/m4/look_panel_far.bin",
  "helix-floor/floor/m4/io_meter.bin",
  "helix-floor/floor/m4/look_reset.bin",
  "helix-floor/floor/m4/m0_idle.bin",
  "helix-floor/floor/m4/look_boot_1001fb34.bin",
  "helix-floor/floor/m4/look_boot_1001fedc.bin",
  "helix-floor/floor/m4/metronome.json",         // the metronome's code, compiled ahead of time (m4/metronome.json lists it)
  "helix-floor/floor/m4/m0_click.bin",
  "helix-floor/floor/m4/metronome_100119a4_look.bin",
  "helix-floor/floor/m4/metronome_100119a4_1001fd7f.bin",
  "helix-floor/floor/m4/metronome_100119a4_1001f9d7.bin",
  "helix-floor/floor/m4/metronome_100119a4_100143a1.bin",
  "helix-floor/floor/m4/metronome_10016000_look.bin",
  "helix-floor/floor/m4/metronome_10016000_1001fd7f.bin",
  "helix-floor/floor/m4/metronome_10016000_1001f9d7.bin",
  "helix-floor/floor/m4/metronome_10016000_100189fd.bin",
  "helix-floor/floor/m4/metronome_10018000_look.bin",
  "helix-floor/floor/m4/metronome_10018000_1001f9d7.bin",
  "helix-floor/floor/m4/metronome_10018000_1001a9fd.bin",
  "helix-floor/floor/m4/browse.json",            // browsing settings' code, compiled ahead of time (m4/browse.json lists it)
  "helix-floor/floor/m4/browse.bin",
  "helix-floor/floor/m4/look_panel_browse.bin",
  "helix-floor/floor/m4/look_panel_far_browse.bin",
  "helix-floor/floor/sounds/metronome/agogo_beat1.wav",
  "helix-floor/floor/sounds/metronome/agogo_normal.wav",
  "helix-floor/floor/sounds/metronome/claves_beat1.wav",
  "helix-floor/floor/sounds/metronome/claves_normal.wav",
  "helix-floor/floor/sounds/metronome/count_eight.wav",
  "helix-floor/floor/sounds/metronome/count_eleven.wav",
  "helix-floor/floor/sounds/metronome/count_five.wav",
  "helix-floor/floor/sounds/metronome/count_four.wav",
  "helix-floor/floor/sounds/metronome/count_nine.wav",
  "helix-floor/floor/sounds/metronome/count_one.wav",
  "helix-floor/floor/sounds/metronome/count_seven.wav",
  "helix-floor/floor/sounds/metronome/count_six.wav",
  "helix-floor/floor/sounds/metronome/count_ten.wav",
  "helix-floor/floor/sounds/metronome/count_three.wav",
  "helix-floor/floor/sounds/metronome/count_twelve.wav",
  "helix-floor/floor/sounds/metronome/count_two.wav",
  "helix-floor/floor/sounds/metronome/cowbell_beat1.wav",
  "helix-floor/floor/sounds/metronome/cowbell_normal.wav",
  "helix-floor/floor/sounds/metronome/stick_beat1.wav",
  "helix-floor/floor/sounds/metronome/stick_normal.wav",
  "helix-floor/floor/sounds/metronome/woodblock_beat1.wav",
  "helix-floor/floor/sounds/metronome/woodblock_normal.wav",
  "tools/hxf.py",
  "tools/hxf_ram.py",                                // (stage_metro: the boot loader's checks)
  "tools/l6ia.py",
  "tools/l6ia_verify.py",
  "tools/patch_amp.py",
  "tools/kit_patch_amp.py",
  "tools/sharc/entry4_blob.py",
  "tools/sharc/nam_lite.py",
  "tools/sharc/nam_multi.py",
  "tools/sharc/nam_multi_kernel.asm",
  "tools/sharc/nam_pack.py",
  "tools/sharc/sasm.py",
  "tools/sharc/ssim.py",
];
// NAM Full's build (build_floor2.py --mix ...F): fetched by the first NAM Full build only, not at page load
var FULL_SOURCES = [
  "helix-floor/floor/stage_full.py",                 // (stage_main loads it with NAM_FULL=1)
  "helix-floor/floor/a2_ref.py",
  "helix-floor/floor/build_floor2.py",
  "helix-floor/floor/usb_fix_stage.py",              // (the USB fixes, for U)
  "helix-floor/floor/fn2_checks.py",
  "helix-floor/floor/fn2_ep.py",
  "helix-floor/floor/fn2_layout.py",
  "helix-floor/floor/fn6_island.py",
  "helix-floor/floor/fn6_relink.py",
  "helix-floor/floor/fn6a_images.py",
  "helix-floor/floor/fn6a_island.py",
  "helix-floor/floor/fn6b_f0l.py",
  "helix-floor/floor/fn6b_images.py",
  "helix-floor/floor/fn6b_island.py",
  "helix-floor/floor/fn6c_checks.py",
  "helix-floor/floor/fn6c_images.py",
  "helix-floor/floor/fn6c_tone.py",
  "helix-floor/floor/fn_arm_checks.py",
  "helix-floor/floor/full_classes.py",               // (NAM Full with K or H)
  "helix-floor/floor/fn_irq.py",
  "helix-floor/floor/fn_link_hook.py",
  "helix-floor/floor/fn_overlay.py",
  "helix-floor/floor/fn_profile.py",
  "helix-floor/floor/fullnam_cost.py",
  "helix-floor/floor/fullnam_lock.py",
  "helix-floor/floor/fullnam_route.py",
  "helix-floor/floor/nam_full2_floor.py",
  "helix-floor/floor/nam_full_floor.py",
  "helix-floor/floor/nam_full_raw.py",
  "helix-floor/floor/nam_full_simd.py",
  "helix-floor/floor/stallmap.py",
  "helix-floor/floor/t2_layout.py",
  "helix-floor/floor/fn_chip_pre.py",                 // (fn6a_images reads its text)
  "helix-floor/floor/fn_meter.py",                    // (fn6_relink / fn6b_f0l import it only for --meter with NAM Full, a PC test image)
  "helix-floor/floor/auto/floor_emmc.py",            // (fn6c_checks reads its store constants from its text)
  "helix-floor/floor/m4/nam_afb.bin",
  "helix-floor/floor/m4/nam_afb.json",
  "helix-floor/floor/m4/nam_afb_lite.bin",
  "helix-floor/floor/m4/nam_afb_lite.json",
  "helix-floor/floor/m4/nam_title.bin",
  "helix-floor/floor/m4/nam_title.json",
  "helix-floor/floor/amp_list.py",                   // the NAM features (NAM_FEATURES: every mix with NAM Full and Look A)
  "helix-floor/floor/full_note.py",
  "helix-floor/floor/path_note.py",                  // ("Used by NAM Full" on the stock's screens)
  "helix-floor/floor/m4/path_note.bin",
  "helix-floor/floor/version_knob.py",
  "helix-floor/floor/m4/amp_list.bin",
  "helix-floor/floor/m4/amp_list.json",
  "helix-floor/floor/m4/version_knob.bin",
  "helix-floor/floor/m4/version_knob.json",
  "helix-floor/floor/m4/look_a_nam.json",            // (Look A's variants: amp_list and full_note read every manifest)
  "helix-floor/floor/m4/look_a_nam_browse.json",
  "helix-floor/floor/m4/look_a_note.json",
  "helix-floor/floor/m4/look_a_note_browse.json",
  "helix-floor/floor/m4/look_a_nam_note.json",
  "helix-floor/floor/m4/look_a_nam_note_browse.json",
  "helix-floor/floor/m4/look_a_nam_note_violet.json",
  "helix-floor/floor/m4/look_a_nam_note_violet_browse.json",
  "helix-floor/floor/m4/look_panel_nam_note_violet_browse.bin",      // (the page's: all four, with browsing settings)
  "helix-floor/floor/m4/look_panel_far_nam_note_violet_browse.bin",
];

// The Floor's options in a Helix LT or Rack file (helix-floor/models/build_model.py: build_floor2.py with the model's addresses,
// docs/MODELS_PORT.md). Fetched by the first such build only, with FULL_SOURCES (build_floor2.py is among them).
var MODEL_SOURCES = [
  "helix-floor/models/build_model.py",
  "helix-floor/models/relink.py",
  "helix-floor/floor/test_phones_menu.py",           // (build_floor2.py runs it on a build with H)
];
var MODEL_TABLES = {
  Helix_LT: ["helix-floor/models/lt.json", "helix-floor/models/lt_dsp_opt_floor.json"],
  Helix_Rack: ["helix-floor/models/rack.json", "helix-floor/models/rack_dsp_opt_floor.json"],
};
// What the page offers there (build_model.py CAN has the store too: it writes the memory card raw, and how these models use
// theirs is not checked yet).
var MODEL_MIX = { Helix_LT: "SPMDWNLIVUKBO5", Helix_Rack: "SPMDWNIUKBOH5" };

var DRIVER = [
  "import contextlib, hashlib, io, os, runpy, sys",
  "os.chdir('/repo')",
  "sys.modules['capstone'] = None          # (listing only; not in Pyodide)",
  "def setenv(pairs):",
  "    for k in [k for k in os.environ if k.startswith(('NAM_', 'METRO', 'BROWSE'))]:",
  "        del os.environ[k]",
  "    os.environ.update(pairs)",
  "    # the stages' modules read these when first imported: forget them, so each build sees its own toggles",
  "    for n, m in list(sys.modules.items()):",
  "        if str(getattr(m, '__file__', '') or '').startswith('/repo/'):",
  "            del sys.modules[n]",
  "def run(argv):",
  "    out = io.StringIO()",
  "    sys.argv = list(argv)",
  "    try:",
  "        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):",
  "            runpy.run_path(argv[0], run_name='__main__')",
  "    except SystemExit as e:",
  "        if e.code not in (None, 0):",
  "            raise RuntimeError(out.getvalue() + str(e.code))",
  "    return out.getvalue()",
  "def md5(path):",
  "    return hashlib.md5(open(path, 'rb').read()).hexdigest()",
].join("\n");

var py = null, fullLoaded = false;                   // fullLoaded: FULL_SOURCES fetched (by the first NAM Full build)

function post(m, t) { self.postMessage(m, t || []); }

async function put(rel) {
  var r = await fetch("../" + rel);
  if (!r.ok) throw new Error("Could not load " + rel + " (" + r.status + ")");
  var data = new Uint8Array(await r.arrayBuffer());
  py.FS.mkdirTree("/repo/" + rel.split("/").slice(0, -1).join("/"));
  py.FS.writeFile("/repo/" + rel, data);
}

async function boot() {
  importScripts(PYODIDE + "pyodide.js");
  var p = await loadPyodide({ indexURL: PYODIDE });
  await p.loadPackage(["numpy", "pillow"]);
  py = p;
  try {
    for (var i = 0; i < SOURCES.length; i++) await put(SOURCES[i]);
    await put(SPLASH);
  } catch (e) { py = null; throw e; }
  py.runPython(DRIVER);
}

function mixOf(o) {
  return (o.splash ? "S" : "") + (o.pedal ? "P" : "") + (o.meter && o.focus ? "M" : o.meter ? "D" : o.focus ? "W" : "") +
    (o.names ? "N" : "") + (o.look ? "L" : "") + (o.store ? "C" : "") + (o.full ? "F" : "") + (o.filter ? "I" : "") +
    (o.live ? "V" : "") + (o.fixes ? "U" : "") + (o.key ? "K" : "") + (o.keymore ? "B" : "") + (o.keyout ? "O" : "") + (o.phones ? "H" : "") + (o.input ? "5" : "");
}

// The build's environment (build_floor2.py --mix sets the same: MIX_BASE_ENV, MIX_STORE, MIX_TOGGLE_ENV, MIX_FULL_DROPS)
function envOf(o) {
  var env = Object.assign({}, BASE_ENV);
  Object.keys(TOGGLE_ENV).forEach(function (k) { if (o[k]) Object.assign(env, TOGGLE_ENV[k]); });
  if (o.focus && !o.meter) Object.assign(env, TOGGLE_ENV.focusOnly);
  if (o.full) {                                      // NAM Full has the store, with --full's own profile
    Object.assign(env, TOGGLE_ENV.store);
    FULL_DROPS.forEach(function (k) { delete env[k]; });
  }
  if (namFeatures(o)) Object.assign(env, NAM_FEATURES);
  env.METRO_MIX = mixOf(o).replace("W", "M");        // (stage_metro.py: which parts Look A, Focus View and NAM Full bring)
  return env;
}

// The last step, for every model: the USB fixes and the build tag on the finished file (models/usb_fix.py; the bytes
// build_floor2.py's own stages make). tag: null = the fixes, else the tag alone.
function finish(run, tag) {
  var argv = ["helix-floor/models/usb_fix.py", "/work/out.hxf", "-o", "/work/fin.hxf"];
  py.globals.get("setenv")(py.toPy(new Map()));
  post({ type: "log", text: run(py.toPy(tag === null ? argv : argv.concat(["--no-stall", "--no-click", "--tag", tag]))) });
  py.FS.unlink("/work/out.hxf");
  py.FS.rename("/work/fin.hxf", "/work/out.hxf");
}
var TAG_RULE = /^[A-Za-z0-9 ._+-]{1,9}$/;            // (stage_build_tag.check_tag's)

// A model without the Floor's options: its stock file, or the file web/firmware-worker.js made from it (made)
async function buildOther(stock, options, made) {
  var n = 0, of = 2 + (options.fixes ? 1 : 0) + (options.tag ? 1 : 0);
  function step(text) { post({ type: "progress", step: ++n, of: of, text: text }); }
  step("Loading Python and the build tools (first time: about a minute)");
  if (!py) await boot();
  var run = py.globals.get("run"), md5 = py.globals.get("md5");
  py.FS.mkdirTree("/work");
  py.FS.writeFile("/work/out.hxf", new Uint8Array(stock));
  step("Checking your file");
  var got = md5("/work/out.hxf"), model = MODELS[got];
  if (made ? model : !model || model === "Helix_Floor") throw new Error("This is not one of Line 6's 3.80.0 files (" + got + ").");
  model = made || model;
  if (options.fixes) { step("Adding the USB fix"); finish(run, null); }
  if (options.tag) { step("Adding the build tag"); finish(run, options.tag); }
  var name = model + "_v3.80.0" + (made ? "_NAM_A2_Lite" : "") + (options.fixes ? "_USBFIX" : "");
  handOver(name, options, { mix: null, reference: "none", tested: false, live: null });
}

// The Floor's options for a Helix LT or Rack: build_model.py makes the whole build in one step
async function buildModel(stock, options) {
  var n = 0, of = 3 + (options.tag ? 1 : 0), mix = mixOf(options) || "none";
  function step(text) { post({ type: "progress", step: ++n, of: of, text: text }); }
  step("Loading Python and the build tools (first time: about a minute)");
  if (!py) await boot();
  var run = py.globals.get("run"), md5 = py.globals.get("md5");
  py.FS.mkdirTree("/work/fn");
  py.FS.writeFile("/work/stock.hxf", new Uint8Array(stock));
  step("Checking your file");
  var got = md5("/work/stock.hxf"), model = MODELS[got];
  if (!MODEL_MIX[model]) throw new Error("This is not Line 6's 3.80.0 file for Helix LT or Rack (" + got + ").");
  for (var c of mix === "none" ? "" : mix)
    if (MODEL_MIX[model].indexOf(c) < 0) throw new Error("Option " + c + " can't be in a build for " + model.replace(/_/g, " ") + ".");
  if (!fullLoaded) {
    for (var i = 0; i < FULL_SOURCES.length; i++) await put(FULL_SOURCES[i]);
    fullLoaded = true;
  }
  for (var f of MODEL_SOURCES.concat(MODEL_TABLES[model], options.names ? [NAMES_CSV] : [])) await put(f);
  step("Building the firmware (a few minutes; the browser may look stuck)");
  py.globals.get("setenv")(py.toPy(new Map(Object.entries({ NAM_STAGE_DIR: "/work/fn", METRONOME: "0", BROWSE: "1" }))));
  var live = null;
  try {
    post({ type: "log", text: run(py.toPy(["helix-floor/models/build_model.py", "/work/stock.hxf", "--mix", mix, "-o", "/work/fn/out.hxf"])) });
    try { live = JSON.parse(py.FS.readFile("/work/fn/out.hxf.live.json", { encoding: "utf8" })); } catch (e) { }
    py.FS.rename("/work/fn/out.hxf", "/work/out.hxf");
  } finally {
    py.runPython("import shutil; shutil.rmtree('/work/fn', ignore_errors=True)");
    py.FS.unlink("/work/stock.hxf");
  }
  var ref = (MODEL_REFERENCE[model] || {})[mix], out = ref ? md5("/work/out.hxf") : null;
  if (options.tag) { step("Adding the build tag"); finish(run, options.tag); }
  handOver(model + "_v3.80.0_UNBOUND" + (mix === "none" ? "" : "_" + mix), options, { mix: mix, live: live,
    reference: !ref ? "none" : ref === out ? "match" : "differs", tested: false });
}

// The finished /work/out.hxf to the page
function handOver(name, options, more) {
  var bytes = py.FS.readFile("/work/out.hxf"), sum = py.globals.get("md5")("/work/out.hxf");
  if (more.live) { more.live.hxf_md5 = sum; more.live = JSON.stringify(more.live, null, 1); }   // (as build_floor2.py writes it)
  py.FS.unlink("/work/out.hxf");
  var buf = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  var file = name + (options.tag ? "_" + options.tag.replace(/[^A-Za-z0-9]/g, "-") : "") + ".hxf";
  post(Object.assign({ type: "done", file: file, bytes: buf, md5: sum }, more), [buf]);
}

async function build(stock, options, made) {
  if (options.tag && !TAG_RULE.test(options.tag)) throw new Error("The build tag: 1 to 9 letters, digits, spaces or . _ + -");
  if (options.other && options.unbound) return buildModel(stock, options);
  if (options.other) return buildOther(stock, options, made);
  if (options.full && options.pedal) throw new Error("NAM Full already includes NAM Pedal and Lite blocks: switch NAM Pedal and Lite blocks off.");
  if (options.look && !(options.meter && options.focus)) throw new Error("The new screens need the DSP meter and Focus View: switch both on too.");
  if (options.live && !(options.meter && options.focus)) throw new Error("Live look needs the DSP meter and Focus View: switch both on too.");
  if (options.keymore && !options.key) throw new Error("More sidechain blocks need the hard gate with a sidechain: switch it on too.");
  if (options.keyout && !options.key) throw new Error("SC Listen Output needs the hard gate with a sidechain: switch it on too.");
  if (options.look && options.pedal && options.filter && (options.names || options.live) && !options.store && !options.full)
    throw new Error("The new screens, NAM Pedal and Lite blocks and the IR/NAM filter, with real-gear names or live look, do not fit in the firmware's free room together without the NAM store: with the store their modules move into the larger space the store build makes, so switch the NAM store on (or one of them off).");
  if (options.full) options = Object.assign({}, options, { store: false });   // NAM Full already includes the NAM store (no C)
  var mix = mixOf(options), n = 0;
  var total = (options.full ? 2 : 10 + (options.fixes ? 3 : 0) + (options.splash ? 1 : 0) + (options.look ? 1 : 0) + (options.key ? 2 : 0) + (options.phones ? 1 : 0)) +
    (options.tag ? 1 : 0);
  function step(text) { post({ type: "progress", step: ++n, of: total, text: text }); }
  step("Loading Python and the build tools (first time: about a minute)");
  if (!py) await boot();
  if (options.full && !fullLoaded) {
    for (var i = 0; i < FULL_SOURCES.length; i++) await put(FULL_SOURCES[i]);
    fullLoaded = true;
  }
  var run = py.globals.get("run"), md5 = py.globals.get("md5");
  var env = envOf(options);
  if (options.full) env.NAM_STAGE_DIR = "/work/fn";  // (build_floor2.py's stage files)
  py.globals.get("setenv")(py.toPy(new Map(Object.entries(env))));
  py.FS.mkdirTree("/work");
  py.FS.writeFile("/work/stock.hxf", new Uint8Array(stock));
  if (options.names) {
    await put(NAMES_CSV);
    py.FS.writeFile("/work/names.csv", py.FS.readFile("/repo/" + NAMES_CSV));
  }
  var got = md5("/work/stock.hxf");
  if (got !== STOCK_MD5) {
    throw new Error("This is not Line 6's Helix Floor 3.80.0 file (" + got + "). You need " +
      "Helix_Floor_v3.80.0_0x7d01f5efb.hxf, unchanged.");
  }
  var F = "helix-floor/floor/", cur = "/work/s0.l6ia", k = 0;
  function stage(text, argv) {                       // argv(in, out)
    step(text);
    var next = "/work/s" + (++k) + ".l6ia";
    post({ type: "log", text: run(py.toPy(argv(cur, next))) });
    try { py.FS.unlink(cur); } catch (e) { /* (memory) */ }
    cur = next;
  }
  var live = null;                                   // the live tools' addresses for this image (stage_main writes it)
  if (options.full) {
    // NAM Full: build_floor2.py's own sequence, the command its REFERENCE MD5 comes from on a PC (its clean stages, the
    // NAM Full steps, the boot screen, the new screens, the packing), in one step
    step("Building the firmware with NAM Full (several minutes; the browser may look stuck)");
    py.FS.mkdirTree("/work/fn");
    try {
      post({ type: "log", text: run(py.toPy([F + "build_floor2.py", "/work/stock.hxf", "--mix", mix, "-o", "/work/fn/out.hxf"])) });
      live = JSON.parse(py.FS.readFile("/work/fn/out.hxf.live.json", { encoding: "utf8" }));
      py.FS.rename("/work/fn/out.hxf", "/work/out.hxf");
    } finally {
      py.runPython("import shutil; shutil.rmtree('/work/fn', ignore_errors=True)");   // (memory: its stage files)
    }
  } else {
    step("Unpacking your stock file");
    run(py.toPy(["tools/hxf.py", "unpack", "/work/stock.hxf", cur]));
    stage("Making room in the DSP memory", function (a, b) { return [F + "stage_slots2.py", a, b]; });
    stage("Adding the NAM model", function (a, b) { return [F + "stage_model.py", a, b]; });
    stage("Assembling the NAM kernel", function (a, b) { return [F + "stage_kernel.py", a, b]; });
    function fix3() { stage("Fixing the stereo 3-Band Comp", function (a, b) { return [F + "stage_3band_fix.py", a, b]; }); }
    if (options.fixes && options.keymore) fix3();    // (first: 3-Band Comp SC is a copy of it)
    if (options.fixes) stage("Fixing the stereo Horizon Drive", function (a, b) { return [F + "stage_hdrive_fix.py", a, b]; });
    if (options.key) stage(options.keymore ? "Adding the sidechain blocks" : "Adding the hard gate with a sidechain", function (a, b) { return [F + "stage_sidechain.py", a, b]; });
    stage("Patching the main program", function (a, b) { return [F + "stage_main.py", a, b]; });
    try {
      var liveText = py.FS.readFile(cur + ".live.json", { encoding: "utf8" });
      live = JSON.parse(liveText); py.FS.unlink(cur + ".live.json");
      py.FS.writeFile("/work/live.json", liveText);  // (stage_look reads the meter's addresses from it)
    } catch (e) { }
    if (options.phones) stage("Adding Headphones Monitor", function (a, b) { return [F + "stage_phones_menu.py", a, b]; });
    var v = run(py.toPy(["tools/l6ia_verify.py", cur]));
    if (v.indexOf("ALL OK") < 0) throw new Error("The firmware check failed:\n" + v);
    stage("Adding the faster DSP code", function (a, b) { return [F + "stage_dsp_opt.py", a, b, F + "dsp_opt_floor.json"]; });
    if (options.splash) stage("Adding the boot screen", function (a, b) { return [F + "stage_splash.py", a, b, SPLASH]; });
    if (options.look) {
      if (!live) throw new Error("The build left no addresses for the new screens (no .live.json).");
      stage("Adding the new screens", function (a, b) { return [F + "stage_look.py", "--l6ia", a, b, "--live", "/work/live.json"]; });
    }
    if (!live) throw new Error("The build left no addresses for the metronome (no .live.json).");
    stage("Adding the metronome", function (a, b) { return [F + "stage_metro.py", a, b, "--live", "/work/live.json"]; });
    stage("Adding browsing settings", function (a, b) { return [F + "stage_browse.py", a, b]; });
    if (options.fixes && !options.keymore) fix3();
    if (options.key) {
      stage("Adding SC Listen", function (a, b) { return [F + "stage_sidechain.py", "--graphs", a, b]; });
      post({ type: "log", text: run(py.toPy([F + "stage_sidechain.py", "--check", cur])) });
    }
    step("Packing the firmware file (checks every partition's size)");
    post({ type: "log", text: run(py.toPy([F + "floor_hxf.py", "pack", cur, "/work/out.hxf", "--donor", "/work/stock.hxf"])) });
  }
  if (options.fixes && !options.full) { step("Adding the USB fix"); finish(run, null); }   // (NAM Full: build_floor2.py did)
  var ref = REFERENCE[mix], out = ref ? md5("/work/out.hxf") : null;      // (compared before the tag goes in)
  if (options.tag) { step("Adding the build tag"); finish(run, options.tag); }
  [cur, "/work/stock.hxf", "/work/live.json"].forEach(function (p) { try { py.FS.unlink(p); } catch (e) { } });
  handOver("Helix_Floor_v3.80.0_UNBOUND" + (mix ? "_" + mix : ""), options, { mix: mix, live: live,
    reference: !ref ? "none" : ref === out ? "match" : "differs", tested: !!ref && TESTED[mix] === out });
}

// A build that stops because its modules are too big says so in the page's words, with the build's own line behind it
function explain(text, o) {
  var m = /AssertionError: (.*(?:do(?:es)? not fit|bytes, room).*)/.exec(text);
  if (!m) return text;
  return "These options do not fit in the firmware's free room together: switch one of them off" +
    (o.other || o.full || o.store ? "." : ", or the NAM store on (its builds have more room).") + "\n(" + m[1] + ")";
}

self.onmessage = function (ev) {
  build(ev.data.stock, ev.data.options, ev.data.made).catch(function (err) { post({ type: "error", text: explain(String(err && err.message || err), ev.data.options) }); });
};
