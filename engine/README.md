# The game's own Godot player and launcher

`dist/FireAndWind.exe` is about 14 MB. Two things here make it that small:

1. **A Godot player built for this game** (`fireandwind_player.exe`, 18.6 MB; Godot's stock one is 109 MB). It's the
   same Godot 4.7.2, built with `size_2d.py` and `fire_and_wind.build`:
   - 2D only, with no 3D, physics, navigation or VR
   - OpenGL only
   - only the modules the game uses: GDScript, FreeType, the simple text server and WebP
   - no advanced UI: `godot/rich_label.gd` draws the battle panel's coloured text instead
   - no SVG: `screens.gd` draws its own check boxes
   - 168 unused classes switched off by the build profile
2. **A launcher** (`fw_pack/`, Rust, 254 KB, no crates). It carries the player and the game compressed with Windows'
   own LZMS compressor (cabinet.dll). On first start it unpacks them to `%LOCALAPPDATA%\FireAndWind\engine\`
   (27 MB, about 0.3 s) and runs them from there. Later starts reuse that copy, and a new version replaces the old one.

The game's pictures are lossless WebP too: the same pixels as the PNGs, in about 40% of the bytes.

## Size (2026-12-21)

| | Stock Godot | This build |
|---|---|---|
| player | 109.3 MB | 18.6 MB |
| game files | 18.0 MB | 8.6 MB |
| one exe for players | 127.0 MB | **14.0 MB** packed |

## Rebuild

Needs the Godot 4.7.2 source (`godot-4.7.2-stable.tar.xz` from Godot's GitHub releases, checked against
`SHA512-SUMS.txt`), SCons (`pip install scons`), Visual Studio Build Tools 2022 with the Windows SDK, and Rust with
the MSVC toolchain. On this PC the source is in `C:\Users\leadi\projects\godot_build\src\godot-4.7.2-stable` and
SCons in `godot_build\.venv`.

    # the player, from the Godot source folder (about 1.5 minutes on 20 threads)
    scons profile=<this folder>/size_2d.py build_profile=<this folder>/fire_and_wind.build d3d12=no vulkan=no angle=no accesskit=no sdl=no -j20
    copy bin\godot.windows.template_release.x86_64.exe <this folder>\bin\fireandwind_player.exe

    # the launcher
    cd fw_pack && cargo +stable-x86_64-pc-windows-msvc build --release --offline
    copy target\release\fw_pack.exe ..\bin\fw_pack.exe

    # the game: uses bin/ when it's there, otherwise Godot's stock template, uncompressed
    godot --headless --path ../godot -s tools/build_exe.gd

The Windows build insists on `d3d12=no` and the other driver switches being given on the command line as well.
`make_profile.py` writes `fire_and_wind.build`. Before taking a class out of it, search the game's scripts for it.
A class the game does use fails at start-up with "Cannot infer the type", or reports a missing class.

## Check a build

    FireAndWind.exe --headless -- --self-test                 # plays chapter 1 by itself; prints SELF TEST: PASS
    FireAndWind.exe -- --self-test --shots=C:\some\folder     # in a window: pictures of the title, brief, camp, beliefs, battle, side view

Godot's release player can't run the test scripts in `godot/tests/`; run those with the Godot editor.

## Known trade-offs

- Writing an unpacked exe to disk and starting it is what some antivirus programs watch for. Nothing has flagged it
  here, but it hasn't been tried on other machines.
- The simple text server lays out left-to-right scripts only. Fine for English; a translation into Arabic or Hindi
  would need `module_text_server_adv_enabled` (about 2 to 3 MB more before packing).
