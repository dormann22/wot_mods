"""Sound names in nevek.csv (id;nev;forras). forras: kezi = typed, gep = recognised."""
import csv, os, shutil


class Names:
    def __init__(self, path):
        self.path = path
        self.rows = {}
        if os.path.isfile(path):
            shutil.copy2(path, path + '.bak')  # state before this session
            with open(path, encoding='utf-8-sig', newline='') as f:
                for r in csv.DictReader(f, delimiter=';'):
                    if r.get('nev'):
                        self.rows[int(r['id'])] = (r['nev'], r.get('forras') or 'kezi')

    def get(self, wid):
        return self.rows.get(wid, ('', ''))[0]

    def source(self, wid):
        return self.rows.get(wid, ('', ''))[1]

    def set_manual(self, wid, text):
        self._set(wid, text, 'kezi')

    def set_machine(self, wid, text):
        """Fills only an empty name. -> True if it was stored."""
        if self.get(wid) or not text.strip():
            return False
        self._set(wid, text, 'gep')
        return True

    def _set(self, wid, text, source):
        text = ' '.join(text.replace(';', ',').split())
        if text:
            self.rows[wid] = (text, source)
        else:
            self.rows.pop(wid, None)
        with open(self.path + '.tmp', 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.writer(f, delimiter=';')
            w.writerow(['id', 'nev', 'forras'])
            w.writerows([i, n, s] for i, (n, s) in sorted(self.rows.items()))
        os.replace(self.path + '.tmp', self.path)
