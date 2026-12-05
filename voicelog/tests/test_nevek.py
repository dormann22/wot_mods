import os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nevek


class NamesTest(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), 'nevek.csv')

    def test_machine_text_never_overwrites_a_name(self):
        n = nevek.Names(self.path)
        n.set_manual(1, 'sajat nev')
        self.assertFalse(n.set_machine(1, 'gepi'))
        self.assertTrue(n.set_machine(2, 'gepi; ket\nsor'))
        self.assertEqual((n.get(1), n.source(1)), ('sajat nev', 'kezi'))
        self.assertEqual((n.get(2), n.source(2)), ('gepi, ket sor', 'gep'))

    def test_saved_and_reloaded(self):
        n = nevek.Names(self.path)
        n.set_machine(2, 'árvíztűrő')
        n.set_manual(3, 'x')
        n.set_manual(3, '')  # cleared by the user
        again = nevek.Names(self.path)
        self.assertEqual((again.get(2), again.source(2)), ('árvíztűrő', 'gep'))
        self.assertEqual(again.get(3), '')

    def test_reads_file_saved_by_the_html_page_and_keeps_a_backup(self):
        with open(self.path, 'w', encoding='utf-8-sig') as f:
            f.write('id;nev\n5;regi\n6;\n')
        n = nevek.Names(self.path)
        self.assertEqual((n.get(5), n.source(5), n.get(6)), ('regi', 'kezi', ''))
        n.set_manual(5, 'uj')
        with open(self.path + '.bak', encoding='utf-8-sig') as f:
            self.assertIn('regi', f.read())


if __name__ == '__main__':
    unittest.main()
