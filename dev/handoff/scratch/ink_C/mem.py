import resource, runpy, sys, time
t = time.time()
s = sys.argv.pop(1)
sys.argv[0] = s
try:
    runpy.run_path(s, run_name='__main__')
finally:
    print('seconds %.0f peak MB %.0f' % (time.time() - t, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024), flush=True)
