"""Relations only, in a work directory that links the baseline's patches. usage: rel.py BASEWORK WORK"""
import json, os, resource, sys, time
sys.path[:0] = ['/home/user/vesuviusmesh']
from foliation import io
from foliation.scroll import Scroll
base, work = sys.argv[1:]
axis = io.load_umbilicus('/home/user/data/paris4/umbilicus.json')
m = json.load(open(base + '/region.json'))
s = Scroll(m['path'], m['origin'], m['shape'], axis, work, m['level'], hand=1, second=m.get('second'))
f = work + '/patches000.npz'
os.path.exists(f) or os.symlink(os.path.abspath(base + '/patches000.npz'), f)
t = time.time()
s.relations()
print('%.0f s, %.1f GB' % (time.time() - t, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6))
