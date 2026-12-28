"""Build a download zip: NAME/README.txt, NAME/relative_windings.json, NAME/surfaces/...

python dev/make_zip.py NAME SURFACES RELATIVE_WINDINGS README_TXT OUT_DIR

Every file of SURFACES goes in, except part.tif and confidence_parts.npz (internal files of foliation-confidence).
Prints the sha256 of the zip.
"""
import hashlib
import os
import sys
import zipfile


def main(name, surfaces, rel, readme, out):
    path = os.path.join(out, name + '.zip')
    tmp = path + '.tmp'
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(readme, f'{name}/README.txt')
        z.write(rel, f'{name}/relative_windings.json')
        for root, dirs, files in os.walk(surfaces):
            dirs.sort()
            for f in sorted(files):
                if f in ('part.tif', 'confidence_parts.npz'):
                    continue
                full = os.path.join(root, f)
                z.write(full, f'{name}/surfaces/' + os.path.relpath(full, surfaces))
    os.replace(tmp, path)
    h = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    print(path, os.path.getsize(path), h)


if __name__ == '__main__':
    main(*sys.argv[1:6])
