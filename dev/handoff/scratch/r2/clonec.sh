cd /tmp/claude-0/s/754604028403/scratchpad/others/r2
export GIT_TERMINAL_PROMPT=0 GIT_LFS_SKIP_SMUDGE=1
for p in Polymindefinitivo/windvote YKZidan/turncount adambetka2/HerculeX mrwatts88/lattice-unroll AndreasHad04/pherc139-unrolled musicowololo-source/sheetwalk axquiles/vesuvius-wraps praysimanjuntak/windcon Lishishui/curlwind pscamillo/winding-ruler praysimanjuntak/onesheet TAUIL-Abd-Elilah/spiral-fit-repair RaduGoga/jury phantom755/scrollread; do
n=${p#*/}
if [ ! -d $n ]; then timeout 300 git -c gc.auto=0 clone -q --filter=blob:none --no-checkout https://github.com/$p $n; fi
git -C $n config gc.auto 0
git -C $n sparse-checkout set --no-cone '/*' '!*.tif' '!*.zip' '!*.npz' '!*.npy' '!*.gz' '!*.png' '!*.jpg' '!*.jpeg' '!*.obj' '!*.ply' '!*.bin' '!*.zst' '!*.pt' '!*.gif' '!*.mp4'
timeout 300 git -c gc.auto=0 -C $n checkout -q
echo "== $n first: $(git -C $n log --reverse --format='%cI %an' | head -1) | last: $(git -C $n log -1 --format='%cI') | commits $(git -C $n rev-list --count HEAD) shallow=$(git -C $n rev-parse --is-shallow-repository) head=$(git -C $n rev-parse --short HEAD) files=$(git -C $n ls-tree -r HEAD --name-only | wc -l) size=$(du -sh $n | cut -f1)"
done
