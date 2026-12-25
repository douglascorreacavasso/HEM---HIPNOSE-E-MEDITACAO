import json,os,time,sys
from pathlib import Path
import webview
from shell_window import options,attach
def run(output):
 out=Path(output)
 html='<!doctype html><html><head><meta charset="utf-8"></head><body style="background:#152237;color:white"><header class="topo" style="display:flex"><h1>Fixture sintética</h1></header><button id="original">Controle original</button></body></html>'
 win=webview.create_window("QA da janela",html=html,width=850,height=650,min_size=(600,450),background_color="#152237",**options())
 shell=attach(win)
 def qa():
  try:
   for i in range(100):
    if getattr(win,"native",None) is not None:break
    time.sleep(.1)
   if not shell.ready.is_set() and getattr(win,"native",None) is not None:shell._shown()
   if not shell.ready.wait(12):raise RuntimeError("shown timeout")
   if shell.error:raise RuntimeError(shell.error)
   win.events.loaded.wait(12)
   for i in range(50):
    if win.evaluate_js("Boolean(document.querySelector('#desktop-shell-controls'))"):break
    time.sleep(.1)
   result={}
   result['dom']=win.evaluate_js("document.querySelectorAll('#desktop-shell-controls button').length===3&&!!document.querySelector('#original')")
   result['aria']=win.evaluate_js("[...document.querySelectorAll('#desktop-shell-controls button')].every(x=>x.getAttribute('aria-label'))")
   result['dragBinding']=win.evaluate_js("typeof document.querySelector('.desktop-shell-drag').onpointerdown==='function'")
   def geometry():
    n=shell.native
    import ctypes
    from System.Windows.Forms import Screen
    result['frameless']=(ctypes.windll.user32.GetWindowLongW(ctypes.c_void_p(n.Handle.ToInt64()),-16)&0x00C00000)==0
    result['round']=n.Region is not None and not n.Region.IsVisible(0,0) and n.Region.IsVisible(n.Width//2,n.Height//2)
    result['resizeEdges']=shell.edge(1,1)==(-1,-1) and shell.edge(n.ClientSize.Width-1,n.ClientSize.Height-1)==(1,1)
    result['resizeBounds']=shell.resize_bounds((100,100,850,650),-100,-100,-1,-1)==(0,0,950,750)
   shell._ui(geometry)
   win.evaluate_js("document.querySelector('[data-action=max]').click()");time.sleep(.4)
   def maxcheck():
    from System.Windows.Forms import FormWindowState,Screen
    n=shell.native;result['max']=n.WindowState==FormWindowState.Maximized and n.Region is None
    result['workarea']=Screen.FromHandle(n.Handle).WorkingArea.Contains(n.Bounds)
   shell._ui(maxcheck)
   win.evaluate_js("document.querySelector('[data-action=max]').click()");time.sleep(.4)
   def restorecheck():
    from System.Windows.Forms import FormWindowState
    n=shell.native;result['restore']=n.WindowState==FormWindowState.Normal and n.Region is not None
   shell._ui(restorecheck)
   win.evaluate_js("document.dispatchEvent(new KeyboardEvent('keydown',{key:' ',code:'Space',altKey:true,bubbles:true}));")
   result['keyboard']=win.evaluate_js("document.activeElement.dataset.action==='min'")
   win.evaluate_js("document.querySelector('[data-action=min]').click()");time.sleep(.4)
   def mincheck():
    from System.Windows.Forms import FormWindowState
    result['min']=shell.native.WindowState==FormWindowState.Minimized
   shell._ui(mincheck);win.restore();time.sleep(.2)
   # Native window only; no desktop rails or app data.
   def screenshot():
    from System.Drawing import Bitmap,Graphics
    b=Bitmap(shell.native.Width,shell.native.Height);g=Graphics.FromImage(b);dc=g.GetHdc()
    try:
     import ctypes
     ctypes.windll.user32.PrintWindow(ctypes.c_void_p(shell.native.Handle.ToInt64()),ctypes.c_void_p(dc.ToInt64()),2)
    finally:g.ReleaseHdc(dc);g.Dispose()
    b.Save(str(out)+'.png');b.Dispose()
   shell._ui(screenshot)
   out.write_text(json.dumps(result),encoding='utf-8')
   win.evaluate_js("document.querySelector('[data-action=close]').click()")
  except Exception as e:
   import traceback
   out.write_text(traceback.format_exc(),encoding='utf-8');win.destroy()
 webview.start(qa,gui='edgechromium',private_mode=True)

if __name__=="__main__":run(sys.argv[1])
