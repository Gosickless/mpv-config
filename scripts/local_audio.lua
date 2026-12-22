local mp = require 'mp'
local utils = require 'mp.utils'

local file = io.open(mp.command_native({'expand-path', '~~/state/audio-languages.json'}), 'rb')
if not file then return end
local languages = utils.parse_json(file:read('*a'))
file:close()
if type(languages) ~= 'table' then
    mp.msg.warn('无法读取本地音轨偏好')
    return
end

mp.add_hook('on_load', 50, function()
    local path = mp.get_property('path', '')
    if path == '' or path:match('^%a[%w+.-]*://') then return end
    local full = mp.command_native({'normalize-path', path})
    local lang = languages[full:gsub('\\', '/'):lower()]
    if type(lang) == 'string' and lang ~= '' then
        mp.set_property('file-local-options/alang', lang)
    end
end)
