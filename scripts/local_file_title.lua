local mp = require 'mp'

-- Release tags can repeat an earlier episode's title. Use the current local
-- filename consistently for the window, OSC and newly saved history entries.
mp.add_hook('on_load', 50, function()
    local path = mp.get_property('path', '')
    if path:match('^%a[%w+.-]*://') then return end
    local title = mp.get_property('filename/no-ext')
    if title and title ~= '' then
        mp.set_property('file-local-options/force-media-title', title)
    end
end)
