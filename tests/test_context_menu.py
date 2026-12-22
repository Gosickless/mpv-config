"""Exercise actual menu positioning with fixed widths and screen dimensions."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

MPV=os.environ.get('RIFE_TEST_MPV')
SOURCE=Path(__file__).resolve().parents[1]/'scripts/context_menu.lua'

@unittest.skipUnless(MPV,'Set RIFE_TEST_MPV for the Lua positioning test')
class MenuTests(unittest.TestCase):
    def test_double_click_stays_in_menu(self):
        with tempfile.TemporaryDirectory(prefix='menu-click-') as tmp:
            script=Path(tmp)/'click.lua'
            script.write_text('''
local function check(condition, message)
 if not condition then mp.msg.error(message); mp.commandv('quit', 1) end
end
local function open(cmd)
 mp.set_property_native('menu-data', {{type='command', title='Test', cmd=cmd}})
 mp.commandv('script-message-to', 'context_menu', 'open')
end
local function click(mode) mp.commandv('mouse', 8, 12, 0, mode) end
local function fullscreen() return mp.get_property_bool('fullscreen') end
local function menu_open() return mp.get_property_native('user-data/mpv/context-menu/open') end
mp.register_event('file-loaded', function()
 open('add brightness 1')
 mp.add_timeout(0.10, function() click('single'); click('single'); click('double') end)
 mp.add_timeout(0.20, function()
  check(menu_open() and mp.get_property_number('brightness') == 2, 'lost menu clicks')
  check(not fullscreen(), 'adjustment toggled fullscreen')
  mp.commandv('keypress', 'ESC')
 end)
 mp.add_timeout(0.30, function() open('cycle mute') end)
 mp.add_timeout(0.40, function() click('single') end)
 mp.add_timeout(0.50, function()
  check(not menu_open() and mp.get_property_bool('mute'), 'menu action did not run')
  click('double')
 end)
 mp.add_timeout(0.60, function() check(not fullscreen(), 'second click leaked after closing menu') end)
 mp.add_timeout(0.85, function() click('double') end)
 mp.add_timeout(0.95, function()
  check(fullscreen(), 'normal double click was not restored')
  mp.commandv('quit', 0)
 end)
end)
''',encoding='utf-8')
            result=subprocess.run([MPV,'--no-config','--load-scripts=no','--load-context-menu=no',
                '--vo=null','--ao=null','--pause','--input-doubleclick-time=300',
                '--script='+str(SOURCE),'--script='+str(script),'av://lavfi:color=size=1280x720'],
                capture_output=True,timeout=10)
            self.assertEqual(result.returncode,0,(result.stdout+result.stderr).decode(errors='replace'))

    def test_direction_inheritance_and_screen_edges(self):
        with tempfile.TemporaryDirectory(prefix='menu-direction-') as tmp:
            script=Path(tmp)/'test.lua'
            script.write_text('''local real_mp=mp
local fake={}
function fake.create_osd_overlay()
 return {update=function() return {x0=0,x1=200} end}
end
function fake.get_property_native(key,default)
 if key=='osd-dimensions' then return {w=1000,h=800} end
 return default
end
function fake.command_native(args) return args[2] end
function fake.register_script_message(...) end
mp=fake
package.loaded['mp.options']={read_options=function(options)
 options.padding_x=0;options.padding_y=0
end}
local file=assert(io.open(SOURCE,'rb'));local code=file:read('*a');file:close()
local scenario=[==[
local entries={{title='Test'}}
local function child()
 local parent=open_menus[#open_menus]
 add_menu(entries,parent.x+parent.width,10)
 return open_menus[#open_menus]
end
add_menu(entries,850,10)
assert(open_menus[1].x==800)
assert(child().x==600)
assert(child().x==400,'descendant switched back to the right')
assert(child().x==200)
assert(child().x==0)
assert(child().x==200,'left edge did not allow switching right')
open_menus={}
add_menu(entries,0,10)
assert(child().x==200)
assert(child().x==400)
assert(child().x==600)
assert(child().x==800)
assert(child().x==600)
assert(child().x==400,'right-edge flip was not inherited')
for _,menu in ipairs(open_menus) do
 assert(menu.x>=0 and menu.x+menu.width<=1000,'menu outside screen')
end
local closed,executed=0,0
close=function() closed=closed+1 end
mp.command=function() executed=executed+1 end
focused_level,focused_index=1,1
for _,cmd in ipairs({'add brightness 1','add contrast -1','set speed 1.5',
 'multiply speed 1.1','add sub-delay .1','add audio-delay -.1',
 'add video-zoom .1','set gamma 0; set brightness 0'}) do
 items={{{data={cmd=cmd}}}}
 activate_focused_item();activate_focused_item()
 assert(closed==0,'adjustment closed menu: '..cmd)
end
assert(executed==16,'repeated adjustment did not run')
for _,cmd in ipairs({'quit','script-binding load_local_subtitle/open','set sid 2'}) do
 items={{{data={cmd=cmd}}}}
 local before=closed
 activate_focused_item()
 assert(closed==before+1,'non-adjustment did not close menu: '..cmd)
end
]==]
local ok,err=pcall(function() assert(loadstring(code..'\\n'..scenario))() end)
mp=real_mp
if not ok then real_mp.msg.error(tostring(err)) end
real_mp.commandv('quit',ok and '0' or '1')
'''.replace('SOURCE',json.dumps(str(SOURCE))),encoding='utf-8')
            result=subprocess.run([MPV,'--no-config','--load-scripts=no','--idle=yes',
                '--vo=null','--ao=null','--script='+str(script)],capture_output=True,timeout=10)
            self.assertEqual(result.returncode,0,(result.stdout+result.stderr).decode(errors='replace'))

if __name__=='__main__':unittest.main()
