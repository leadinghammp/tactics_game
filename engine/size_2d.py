# Godot 4.7.2 release player for Fire & Wind: 2D, OpenGL only, smallest size. See README.md for the command.
platform = "windows"
target = "template_release"
arch = "x86_64"
optimize = "size_extra"
lto = "full"
debug_symbols = False
deprecated = False

# 2D only, no physics bodies, no navigation, no VR
disable_3d = True
disable_physics_2d = True
disable_physics_3d = True
disable_navigation_2d = True
disable_navigation_3d = True
disable_xr = True
disable_advanced_gui = True     # no RichTextLabel, TextEdit, Tree, dialogs... (rich_label.gd draws the panel text)
disable_overrides = True        # no override.cfg next to the exe

# drawing: OpenGL (the project's gl_compatibility renderer) only
vulkan = False
d3d12 = False
use_volk = False
angle = False
opengl3 = True

# no screen reader bridge, game pads, zip reading or Windows speech
accesskit = False
sdl = False
minizip = False
winrt = False

# modules: only what the game uses
modules_enabled_by_default = False
module_gdscript_enabled = True
module_freetype_enabled = True        # the default font (WOFF2, so Brotli stays on)
module_text_server_fb_enabled = True  # simple text layout (English)
module_webp_enabled = True            # maps, sprites and side-view art are lossless WebP
module_svg_enabled = False            # screens.gd draws its own check boxes
