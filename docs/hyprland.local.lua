-- Optional example for ~/.config/hypr/hyprland.local.lua.
-- Check the output names before use. This setup disables the laptop panel
-- even when the external display is disconnected.
hl.monitor({
    output = "HDMI-A-2",
    mode = "2560x1440@100",
    position = "0x0",
    scale = 1,
})
hl.monitor({ output = "eDP-1", disabled = true })

hl.on("hyprland.start", function()
    hl.exec_cmd("hyprpaper")
end)
