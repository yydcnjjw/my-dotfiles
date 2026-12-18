-- Hyprland 0.57
local terminal = "alacritty"
local file_manager = "dolphin"
local menu = "fuzzel"
local mod = "SUPER"

hl.monitor({ output = "", mode = "preferred", position = "auto", scale = "auto" })
hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")

hl.on("hyprland.start", function()
    hl.exec_cmd("waybar")
    hl.exec_cmd("~/.config/hypr/autostart.sh")
end)

hl.config({
    general = {
        gaps_in = 5,
        gaps_out = 20,
        border_size = 1,
        col = {
            active_border = { colors = { "rgba(33ccffee)", "rgba(00ff99ee)" }, angle = 45 },
            inactive_border = "rgba(595959aa)",
        },
        resize_on_border = false,
        allow_tearing = false,
        layout = "master",
    },
    master = { new_status = "master" },
    decoration = {
        rounding = 10,
        rounding_power = 2,
        active_opacity = 1.0,
        inactive_opacity = 1.0,
        shadow = {
            enabled = true,
            range = 4,
            render_power = 3,
            color = "rgba(1a1a1aee)",
        },
        blur = {
            enabled = true,
            size = 3,
            passes = 1,
            vibrancy = 0.1696,
        },
    },
    animations = { enabled = true },
    misc = {
        force_default_wallpaper = -1,
        disable_hyprland_logo = false,
    },
    input = {
        kb_layout = "us",
        kb_variant = "",
        kb_model = "",
        kb_options = "",
        kb_rules = "",
        follow_mouse = 1,
        sensitivity = 0,
        touchpad = { natural_scroll = false },
    },
    cursor = { no_hardware_cursors = true },
})

hl.gesture({ fingers = 3, direction = "horizontal", action = "workspace" })
hl.device({ name = "epic-mouse-v1", sensitivity = -0.5 })

-- Animations
local function bezier(name, x1, y1, x2, y2)
    hl.curve(name, { type = "bezier", points = { { x1, y1 }, { x2, y2 } } })
end

bezier("easeOutQuint", 0.23, 1, 0.32, 1)
bezier("easeInOutCubic", 0.65, 0.05, 0.36, 1)
bezier("linear", 0, 0, 1, 1)
bezier("almostLinear", 0.5, 0.5, 0.75, 1)
bezier("quick", 0.15, 0, 0.1, 1)

local function animate(leaf, speed, curve, style)
    hl.animation({ leaf = leaf, enabled = true, speed = speed, bezier = curve, style = style })
end

animate("global", 10, "default")
animate("border", 5.39, "easeOutQuint")
animate("windows", 4.79, "easeOutQuint")
animate("windowsIn", 4.1, "easeOutQuint", "popin 87%")
animate("windowsOut", 1.49, "linear", "popin 87%")
animate("fadeIn", 1.73, "almostLinear")
animate("fadeOut", 1.46, "almostLinear")
animate("fade", 3.03, "quick")
animate("layers", 3.81, "easeOutQuint")
animate("layersIn", 4, "easeOutQuint", "fade")
animate("layersOut", 1.5, "linear", "fade")
animate("fadeLayersIn", 1.79, "almostLinear")
animate("fadeLayersOut", 1.39, "almostLinear")
animate("workspaces", 1.94, "almostLinear", "fade")
animate("workspacesIn", 1.21, "almostLinear", "fade")
animate("workspacesOut", 1.94, "almostLinear", "fade")
animate("zoomFactor", 7, "quick")

-- Applications and window actions
local exit_session = "command -v hyprshutdown >/dev/null 2>&1 && hyprshutdown || hyprctl dispatch 'hl.dsp.exit()'"
hl.bind(mod .. " + Return", hl.dsp.exec_cmd(terminal))
hl.bind(mod .. " + SHIFT + Q", hl.dsp.window.close())
hl.bind(mod .. " + M", hl.dsp.exec_cmd(exit_session))
hl.bind(mod .. " + E", hl.dsp.exec_cmd(file_manager))
hl.bind(mod .. " + V", hl.dsp.window.float({ action = "toggle" }))
hl.bind(mod .. " + F", hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" }))
hl.bind(mod .. " + D", hl.dsp.exec_cmd(menu))
hl.bind(mod .. " + SHIFT + N", hl.dsp.exec_cmd("makoctl dismiss"))
hl.bind(mod .. " + SHIFT + M", hl.dsp.exec_cmd("makoctl menu -- " .. menu .. " -d"))
hl.bind(mod .. " + CONTROL + N", hl.dsp.exec_cmd("makoctl dismiss --all"))
hl.bind(mod .. " + B", hl.dsp.exec_cmd("~/.config/hypr/toggle-hyprsunset.sh"))
hl.bind(mod .. " + SHIFT + Print", hl.dsp.exec_cmd("flameshot gui"))

local directions = {
    { key = "H", arrow = "left",  x = -100, y = 0 },
    { key = "L", arrow = "right", x = 100,  y = 0 },
    { key = "K", arrow = "up",    x = 0,    y = -100 },
    { key = "J", arrow = "down",  x = 0,    y = 100 },
}

for _, dir in ipairs(directions) do
    hl.bind(mod .. " + " .. dir.arrow, hl.dsp.focus({ direction = dir.arrow }))
    hl.bind(mod .. " + " .. dir.key, hl.dsp.focus({ direction = dir.arrow }))
end
hl.bind(mod .. " + SHIFT + H", hl.dsp.layout("swapwithmaster master"))
hl.bind(mod .. " + SHIFT + L", hl.dsp.layout("swapwithmaster master"))

-- Workspaces and mouse actions
for i = 1, 10 do
    local key = i % 10
    hl.bind(mod .. " + " .. key, hl.dsp.focus({ workspace = i }))
    hl.bind(mod .. " + SHIFT + " .. key, hl.dsp.window.move({ workspace = i, follow = true }))
end
hl.bind(mod .. " + Grave", hl.dsp.workspace.toggle_special("dropdown"))
hl.bind(mod .. " + SHIFT + Minus", hl.dsp.window.move({ workspace = "special:dropdown", follow = true }))
hl.bind(mod .. " + mouse_down", hl.dsp.focus({ workspace = "e+1" }))
hl.bind(mod .. " + mouse_up", hl.dsp.focus({ workspace = "e-1" }))
hl.bind(mod .. " + mouse:272", hl.dsp.window.drag(), { mouse = true })
hl.bind(mod .. " + mouse:273", hl.dsp.window.resize(), { mouse = true })

-- Resize with the arrow keys or H/J/K/L. Return and Escape leave the mode.
hl.bind(mod .. " + R", hl.dsp.submap("resize"))
hl.define_submap("resize", function()
    for _, dir in ipairs(directions) do
        for _, key in ipairs({ dir.key, dir.arrow }) do
            hl.bind(key, hl.dsp.window.resize({ x = dir.x, y = dir.y, relative = true }), { repeating = true })
        end
    end
    hl.bind("Escape", hl.dsp.submap("reset"))
    hl.bind("Return", hl.dsp.submap("reset"))
end)

local passthrough = mod .. " + SHIFT + P"
hl.bind(passthrough, hl.dsp.submap("passthrough"))
hl.define_submap("passthrough", function()
    hl.bind(passthrough, hl.dsp.submap("reset"))
end)

-- Volume and brightness repeat while held. Playback keys fire once.
local function media_key(key, command, repeating)
    hl.bind("XF86" .. key, hl.dsp.exec_cmd(command), { locked = true, repeating = repeating })
end

media_key("AudioRaiseVolume", "wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+", true)
media_key("AudioLowerVolume", "wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-", true)
media_key("AudioMute", "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle", true)
media_key("AudioMicMute", "wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle", true)
media_key("MonBrightnessUp", "brightnessctl -e4 -n2 set 5%+", true)
media_key("MonBrightnessDown", "brightnessctl -e4 -n2 set 5%-", true)
media_key("AudioNext", "playerctl next", false)
media_key("AudioPause", "playerctl play-pause", false)
media_key("AudioPlay", "playerctl play-pause", false)
media_key("AudioPrev", "playerctl previous", false)

-- Hide gaps and window decorations for single tiled and fullscreen windows.
local function no_gaps(name, workspace)
    hl.workspace_rule({ workspace = workspace, gaps_out = 0, gaps_in = 0 })
    hl.window_rule({
        name = name,
        match = { float = false, workspace = workspace },
        border_size = 0,
        rounding = 0,
    })
end

no_gaps("no-gaps-wtv1", "w[tv1]")
no_gaps("no-gaps-f1", "f[1]")

hl.window_rule({
    name = "suppress-maximize-events",
    match = { class = ".*" },
    suppress_event = "maximize",
})

hl.window_rule({
    name = "fix-xwayland-drags",
    match = {
        class = "^$",
        title = "^$",
        xwayland = true,
        float = true,
        fullscreen = false,
        pin = false,
    },
    no_focus = true,
})

hl.window_rule({
    name = "move-hyprland-run",
    match = { class = "hyprland-run" },
    move = "20 monitor_h-120",
    float = true,
})

hl.window_rule({
    name = "flameshot",
    match = { class = "flameshot" },
    animation = "fade",
    rounding = 0,
    border_size = 0,
    fullscreen_state = "0 0",
    float = true,
    pin = true,
    move = { 0, 0 },
})

hl.window_rule({
    name = "fcitx-rules",
    match = { class = "^(org.fcitx.fcitx5-config-qt)$" },
    float = true,
})

hl.window_rule({
    name = "pavucontrol-rules",
    match = { class = "^(org.pulseaudio.pavucontrol)$" },
    float = true,
    size = { 800, 600 },
    center = true,
})

hl.window_rule({
    name = "blueman-rules",
    match = { class = "^(blueman-manager)$" },
    float = true,
    size = { 800, 600 },
    center = true,
})

hl.window_rule({
    name = "pip-rules",
    match = { title = "^(Picture-in-Picture)$" },
    float = true,
    pin = true,
})

hl.window_rule({
    name = "file-dialog-rules",
    match = { title = "^(Save File|All Files)$" },
    float = true,
    center = true,
})

hl.window_rule({
    name = "dropdown-terminal",
    match = { class = "^(dropdown_terminal)$" },
    float = true,
    size = { "monitor_w * 0.6", "monitor_h * 0.5" },
    center = true,
    workspace = "special:dropdown",
})

-- Optional machine-specific settings. See docs/hyprland.local.lua.
pcall(require, "./hyprland.local.lua")
