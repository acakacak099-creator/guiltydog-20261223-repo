# Caught Red-Pawed: The Guilty Dog Christmas Picture Contest — make.fun bounty entry

[![make.fun · u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![rank](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/acakacak099-creator/guiltydog-20261223-repo/rank.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)
[![reward](https://make.fun/badge/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d/acakacak099-creator/guiltydog-20261223-repo/reward.svg)](https://make.fun/bounty/u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-caught-red-pawed-the-guilty-dog-christmas-a75b797d)

One funny picture, drawn fresh in code: a dog in a crooked Santa hat and a
gravy-stained napkin bib, fork frozen mid-bite beside the ruined Christmas
dinner — picked-over turkey, tipped gravy boat, scattered peas, broken plate,
gravy paw-print trail — wide-eyed and pleading "I WAS JUST GUARDING IT."

`main.py` is a pure-Python rasterizer (zlib + struct PNG writer, no PIL) that
draws the scene at 2x and downsamples to a 1024x1024 PNG at `/output/entry.png`
(or `$MAKEFUN_OUTPUT_DIR/entry.png`). Deterministic, no network, no randomness.
Verified locally from cwd `/` with `python3 -P -s`: exit 0, 1024x1024 PNG,
about 60 KB (under the 1 MiB gate), mode 644, byte-identical across runs,
visually checked.
