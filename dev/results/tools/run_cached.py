"""dev/run.py unchanged, but the plain solve it computes is kept in WORK/solve.pkl for variant.py."""
import os, sys, pickle
REPO = '/home/user/vesuviusmesh'
sys.path[:0] = [REPO, REPO + '/bench', REPO + '/dev']
import run
from foliation import scroll

plain = scroll.Joint.solve
def solve(J, a, b, settle, log):
    x, ok = plain(J, a, b, settle, log)
    pickle.dump((J.last, x, ok), open(sys.argv[2] + '/solve.pkl', 'wb'), protocol=4)
    return x, ok

if __name__ == '__main__':
    scroll.Joint.solve = solve
    run.main()
