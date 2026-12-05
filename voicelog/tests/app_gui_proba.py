import os, sys, tempfile, time, tkinter as tk
sys.path.insert(0, os.getcwd()); sys.stdout.reconfigure(encoding='utf-8')
import app, nevek
tmp = os.path.join(tempfile.mkdtemp(), 'nevek.csv')     # never touch the real names
real = nevek.Names
app.nevek.Names = lambda path: real(tmp)
played = []
app.winsound.PlaySound = lambda *a: played.append(a[0])  # silent
root = tk.Tk(); a = app.App(root); root.update()
ids = a.tree.get_children()
def pump(cond, limit=150):  # first CUDA load can be slow
    end = time.time() + limit
    while time.time() < end and not cond():
        root.update(); time.sleep(0.05)
    assert cond(), a.status.cget("text")
print('sorok:', len(ids))
a.tree.selection_set(ids[0]); root.update(); a.play()
pump(lambda: a.text.get())
w = int(ids[0]); print('felismerve:', a.text.get(), '|', a.names.source(w), '| lejatszva:', len(played))
a.text.set('kezi nev'); a.save()
assert (a.names.get(w), a.names.source(w)) == ('kezi nev', 'kezi')
a.play(); root.update(); assert not a.waiting          # named sound is not recognised again
a.again(); pump(lambda: not a.waiting)
assert a.names.source(w) == 'gep'; print('ujra felismerve:', a.names.get(w))
a.tree.selection_set(ids[1]); root.update(); a.play()
a.entry.insert(0, 'eppen irok'); pump(lambda: not a.waiting)
assert a.text.get() == 'eppen irok'                    # typing is not overwritten
a.only_empty.set(False); a.refresh(); a.tree.selection_set(ids[2]); root.update(); a.on_select()
a.text.set('enterrel mentve'); n=len(played); a.entry.focus_force(); root.update(); a.entry.event_generate('<Return>'); root.update()
assert a.names.get(int(ids[2])) == 'enterrel mentve' and a.current == int(ids[3]) and len(played) == n+1, (a.current, len(played), n)
pump(lambda: not a.waiting); print('enter: mentes es kovetkezo OK')
a.only_empty.set(True); a.refresh(); print('nevtelen sorok:', len(a.tree.get_children()))
a.close(); print('OK')
