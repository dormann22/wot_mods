"""WoT hangok: list, play, and name the 320 voice lines."""
import csv, os, queue, threading, tkinter as tk, winsound
from tkinter import messagebox, ttk

import felismero
import nevek

HERE = os.path.dirname(os.path.abspath(__file__))
LANGUAGES = {'automatikus': None, 'magyar': 'hu', 'angol': 'en', 'német': 'de', 'orosz': 'ru'}
STATES = {'szolt': 'szólt', 'talan': 'talán', 'meg_nem': 'még nem', '': ''}


def read_rows(name):
    path = os.path.join(HERE, name)
    if not os.path.isfile(path):
        return []
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))


class App:
    def __init__(self, root):
        self.root = root
        self.names = nevek.Names(os.path.join(HERE, 'nevek.csv'))
        self.sounds = {int(r['id']): r for r in read_rows('lista.csv')}
        self.states = {}
        self.current = None
        self.jobs, self.results = queue.Queue(), queue.Queue()
        self.waiting = set()
        threading.Thread(target=self.worker, daemon=True).start()
        self.build()
        self.refresh()
        root.after(100, self.poll)

    def build(self):
        root = self.root
        root.title('WoT hangok')
        try:
            root.iconbitmap(default=os.path.join(HERE, 'ikon', 'ikon.ico'))
        except tk.TclError:
            pass
        root.geometry('1100x650')
        top = ttk.Frame(root, padding=6)
        top.pack(fill='x')
        ttk.Label(top, text='Nyelv:').pack(side='left')
        self.language = ttk.Combobox(top, values=list(LANGUAGES), state='readonly', width=12)
        self.language.set('magyar')  # auto-detection often fails on very short clips
        self.language.pack(side='left', padx=4)
        self.only_empty = tk.BooleanVar()
        ttk.Checkbutton(top, text='csak a névtelenek', variable=self.only_empty,
                        command=self.refresh).pack(side='left', padx=12)
        ttk.Label(top, text='Keresés:').pack(side='left')
        self.search = tk.StringVar()
        self.search.trace_add('write', lambda *a: self.refresh())
        ttk.Entry(top, textvariable=self.search, width=24).pack(side='left', padx=4)
        ttk.Button(top, text='Állapot frissítése', command=self.refresh).pack(side='right')

        middle = ttk.Frame(root, padding=(6, 0))
        middle.pack(fill='both', expand=True)
        columns = {'nr': ('#', 45), 'nev': ('név / szöveg', 430), 'allapot': ('játékban', 70), 'hossz': ('mp', 50), 'esemenyek': ('események', 400)}
        self.tree = ttk.Treeview(middle, columns=list(columns), show='headings', selectmode='browse')
        for key, (title, width) in columns.items():
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, stretch=key in ('nev', 'esemenyek'))
        bar = ttk.Scrollbar(middle, command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.pack(side='left', fill='both', expand=True)
        bar.pack(side='left', fill='y')
        self.tree.bind('<<TreeviewSelect>>', self.on_select)
        self.tree.bind('<Double-1>', lambda e: self.play())
        self.tree.bind('<space>', lambda e: self.play())
        self.tree.bind('<Return>', lambda e: self.play())

        bottom = ttk.Frame(root, padding=6)
        bottom.pack(fill='x')
        ttk.Button(bottom, text='▶ Lejátszás', command=self.play).pack(side='left')
        self.text = tk.StringVar()
        self.entry = ttk.Entry(bottom, textvariable=self.text, font=('Segoe UI', 12))
        self.entry.pack(side='left', fill='x', expand=True, padx=6)
        self.entry.bind('<Return>', lambda e: self.save_and_next())
        self.entry.bind('<FocusOut>', lambda e: self.save())
        ttk.Button(bottom, text='Újra felismer', command=self.again).pack(side='left')
        self.status = ttk.Label(root, padding=(6, 2),
                                text='Dupla kattintás vagy szóköz: lejátszás. Enter a mezőben: mentés, következő.')
        self.status.pack(fill='x')
        root.protocol('WM_DELETE_WINDOW', self.close)

    def values(self, wid):
        r = self.sounds[wid]
        return (self.order[wid], self.names.get(wid), STATES.get(self.states.get(wid, ''), ''),
                r['hossz_s'], ' '.join(e for e in r['esemenyek'].split() if not e.startswith('id_')))

    def refresh(self):
        self.save()
        self.states = {int(r['id']): r['allapot'] for r in read_rows('jelentes.csv')}
        self.order = {wid: i + 1 for i, wid in enumerate(self.sounds)}
        needle = self.search.get().lower()
        self.current = None
        self.text.set('')
        self.tree.delete(*self.tree.get_children())
        for wid, r in self.sounds.items():
            if self.only_empty.get() and self.names.get(wid):
                continue
            if needle and needle not in ('%s %s %d' % (self.names.get(wid), r['esemenyek'], wid)).lower():
                continue
            self.tree.insert('', 'end', iid=str(wid), values=self.values(wid))

    def update_row(self, wid):
        if self.tree.exists(str(wid)):
            self.tree.item(str(wid), values=self.values(wid))

    def save(self):
        """Stores the field if the user changed it."""
        wid = self.current
        if wid is None or self.text.get() == self.names.get(wid):
            return
        try:
            self.names.set_manual(wid, self.text.get())
        except OSError as e:
            messagebox.showerror('Nem sikerült menteni', 'Be van zárva a nevek.csv (pl. Excel)?\n%s' % e)
            return
        self.update_row(wid)

    def on_select(self, event=None):
        selection = self.tree.selection()
        if not selection or int(selection[0]) == self.current:
            return
        self.save()
        self.current = int(selection[0])
        self.text.set(self.names.get(self.current))

    def save_and_next(self):
        """Enter in the field: store, move to the next row and play it."""
        self.save()
        if self.current is None:
            return
        following = self.tree.next(str(self.current))
        if following:
            self.tree.selection_set(following)
            self.tree.see(following)
            self.tree.focus(following)
            self.play()

    def play(self):
        self.on_select()
        wid = self.current
        if wid is None:
            return 'break'
        winsound.PlaySound(os.path.join(HERE, 'wav', '%d.wav' % wid),
                           winsound.SND_FILENAME | winsound.SND_ASYNC)
        if not self.text.get().strip():
            self.recognize(wid, replace=False)
        return 'break'

    def again(self):
        self.on_select()
        if self.current is not None:
            self.recognize(self.current, replace=True)

    def recognize(self, wid, replace):
        if wid in self.waiting:
            return
        self.waiting.add(wid)
        self.status.config(text='Felismerés… (az első alkalommal tovább tart)')
        self.jobs.put((wid, LANGUAGES[self.language.get()], replace))

    def worker(self):
        recognizer = felismero.Recognizer()
        while True:
            wid, language, replace = self.jobs.get()
            try:
                text, found = recognizer.transcribe(os.path.join(HERE, 'wav', '%d.wav' % wid), language)
                self.results.put((wid, replace, text, found, recognizer.device, None))
            except Exception as e:
                self.results.put((wid, replace, '', '', '', e))

    def poll(self):
        while not self.results.empty():
            self.apply(*self.results.get())
        self.root.after(100, self.poll)

    def apply(self, wid, replace, text, found, device, error):
        self.waiting.discard(wid)
        if error:
            self.status.config(text='Hiba a felismerésben: %s' % error)
            return
        if not text:
            self.status.config(text='Nem találtam beszédet ebben a hangban.')
            return
        typing = wid == self.current and self.text.get() != self.names.get(wid)
        if typing:
            self.status.config(text='Felismerve, de írsz a mezőbe, ezért nem írtam felül: %s' % text)
            return
        if replace:
            self.names.set_manual(wid, '')
        stored = self.names.set_machine(wid, text)
        if stored and wid == self.current:
            self.text.set(self.names.get(wid))
        self.update_row(wid)
        self.status.config(text='Felismerve (%s, %s). Nézd át, a gép tévedhet.'
                           % (found, 'videókártya' if device == 'cuda' else 'processzor'))

    def close(self):
        self.save()
        self.root.destroy()


def main():
    try:  # own taskbar entry, so Windows shows our icon instead of Python's
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('wot-voicelog.hangok')
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    if not read_rows('lista.csv'):
        root.withdraw()
        messagebox.showerror('WoT hangok', 'Nincs lista.csv. Előbb futtasd az extract.py-t.')
        return
    App(root)
    root.mainloop()


if __name__ == '__main__':
    main()
