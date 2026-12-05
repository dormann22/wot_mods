# -*- coding: utf-8 -*-
"""Build script for Special Voices Disabler.

Python 2.7-tel kell futtatni, mert a WoT kliens Python 2.7-es bytecode-ot
(.pyc, magic 62211) tölt be, és ezt csak 2.7-es fordító állítja elő.

Használat:
    python2.7 build.py
        -> dist/specialVoicesDisabler_<verzió>.wotmod

    python2.7 build.py --install "D:\\SteamLibrary\\steamapps\\common\\World of Tanks\\eu"
        -> build, majd másolás a <játék>/mods/<játékverzió>/ mappába
           (a mod korábbi verzióit onnan törli)
"""
from __future__ import print_function

import argparse
import glob
import os
import py_compile
import re
import shutil
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'src', 'mod_special_voices_disabler.py')
META = os.path.join(HERE, 'meta.xml')
DIST = os.path.join(HERE, 'dist')

# A kliens gui/mods/__init__.py a res/scripts/client/gui/mods/ alatt keresi
# a mod_*.pyc fájlokat, ezért kell pont ide kerülnie a csomagban.
PKG_DIR = 'res/scripts/client/gui/mods/'


def read_meta():
    with open(META) as f:
        text = f.read()
    mod_id = re.search(r'<id>\s*(.*?)\s*</id>', text).group(1)
    version = re.search(r'<version>\s*(.*?)\s*</version>', text).group(1)
    return mod_id, version


def build():
    if sys.version_info[:2] != (2, 7):
        sys.exit('Python 2.7 kell a buildhez (most: %s)' % sys.version.split()[0])

    mod_id, version = read_meta()
    if not os.path.isdir(DIST):
        os.makedirs(DIST)
    out = os.path.join(DIST, '%s_%s.wotmod' % (mod_id, version))

    tmp = tempfile.mkdtemp()
    try:
        name = os.path.basename(SRC)
        pyc = os.path.join(tmp, name + 'c')
        # dfile: ez a fájlnév jelenik meg a traceback-ekben a python.log-ban
        py_compile.compile(SRC, cfile=pyc, dfile=name, doraise=True)

        # A .wotmod egy tömörítés NÉLKÜLI zip (ZIP_STORED), különben a kliens
        # nem tudja betölteni. A könyvtár-bejegyzéseket is beletesszük.
        z = zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED)
        try:
            z.write(META, 'meta.xml')
            parts = PKG_DIR.strip('/').split('/')
            for i in range(1, len(parts) + 1):
                z.writestr(zipfile.ZipInfo('/'.join(parts[:i]) + '/'), '')
            z.write(pyc, PKG_DIR + name + 'c')
        finally:
            z.close()
    finally:
        shutil.rmtree(tmp)

    print('built:', out)
    return out


def game_version(game_dir):
    """'<version> v.2.4.2.1 #1011 </version>' -> '2.4.2.1'"""
    with open(os.path.join(game_dir, 'version.xml')) as f:
        m = re.search(r'<version>\s*v\.([\d.]+)', f.read())
    if not m:
        sys.exit('Nem találom a játékverziót a version.xml-ben')
    return m.group(1)


def install(wotmod, game_dir):
    mod_id, _ = read_meta()
    dest = os.path.join(game_dir, 'mods', game_version(game_dir))
    if not os.path.isdir(dest):
        os.makedirs(dest)
    # Két azonos id-jű mod ütközne, ezért a régi verziókat töröljük.
    for old in glob.glob(os.path.join(dest, mod_id + '_*.wotmod')):
        if os.path.basename(old) != os.path.basename(wotmod):
            os.remove(old)
            print('removed old:', old)
    shutil.copy2(wotmod, dest)
    print('installed:', os.path.join(dest, os.path.basename(wotmod)))


def main():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--install', metavar='GAME_DIR',
                   help='WoT kliens mappa (amiben a version.xml van)')
    args = p.parse_args()
    out = build()
    if args.install:
        install(out, args.install)


if __name__ == '__main__':
    main()
