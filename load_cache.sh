#!/bin/bash
# Download the frozen calendar/station CSVs from Dropbox into cache/
# Used by the GitHub workflows, see config/regions/*.yml (cache:)

set -e

DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$DIR/cache"

wget -q -O "$DIR/cache/zurich.csv" 'https://www.dropbox.com/scl/fi/zai25a3tvn9a9nvj9pkuw/zurich.csv?rlkey=4zutnyc0xft7v0afdbqr1081w&dl=0'
wget -q -O "$DIR/cache/zurich_stationen.csv" 'https://www.dropbox.com/scl/fi/ywk1670ep3wqawe87w5ew/zurich_stationen.csv?rlkey=hxgmu9nqvdl8tocp2s5hlr89o&dl=0'

wget -q -O "$DIR/cache/basel.csv" 'https://www.dropbox.com/scl/fi/aar6p4bkmbnj78qgn8ijo/basel.csv?rlkey=fvrmug7m2yp6gp5vophgqhsee&dl=0'
wget -q -O "$DIR/cache/basel_stationen.csv" 'https://www.dropbox.com/scl/fi/lqz11wx6v8tniyzcc71lz/basel_stationen.csv?rlkey=fvxn5higzyk67yvx9yotykn3n&dl=0'

wget -q -O "$DIR/cache/stgallen.csv" 'https://www.dropbox.com/scl/fi/4zjcfonwj2yp3j6dpurtc/stgallen.csv?rlkey=sr2rqwbz08i5kflifc3dig5oc&dl=0'
wget -q -O "$DIR/cache/stgallen_stationen.csv" 'https://www.dropbox.com/scl/fi/jfbmnsw3blexciur1cmqe/stgallen_stationen.csv?rlkey=y3xl4jxlbcsb926mi9cxruq8o&dl=0'

wget -q -O "$DIR/cache/adliswil.csv" 'https://www.dropbox.com/scl/fi/9frl1yp2bicjr2j2tj9w7/adliswil.csv?rlkey=8084wy5r1c132k5pxaf8predp&dl=0'
wget -q -O "$DIR/cache/horgen.csv" 'https://www.dropbox.com/scl/fi/p5rij7l4y72js806y9v8b/horgen.csv?rlkey=fj1j5y8g9kf222izh946utpzs&dl=0'
wget -q -O "$DIR/cache/kilchberg.csv" 'https://www.dropbox.com/scl/fi/kds2n3mls7pk49oymtaqz/kilchberg.csv?rlkey=u3tgngyigadakx1liirnljwfr&e=1&dl=0'
wget -q -O "$DIR/cache/langnau.csv" 'https://www.dropbox.com/scl/fi/xzwap2hstqkjy34g2ykc4/langnau.csv?rlkey=bkcb04jwirvhcrxvbjvd8j16r&dl=0'
wget -q -O "$DIR/cache/richterswil.csv" 'https://www.dropbox.com/scl/fi/q4papyqg3es4emz0dpb93/richterswil.csv?rlkey=0qpczb590b02pkjboh3fkj1r1&dl=0'
wget -q -O "$DIR/cache/rueschlikon.csv" 'https://www.dropbox.com/scl/fi/h8etohrvl1yceohge9t9g/rueschlikon.csv?rlkey=76s484odiap0p660gel1qh6jr&dl=0'
wget -q -O "$DIR/cache/waedenswil.csv" 'https://www.dropbox.com/scl/fi/hwygy4f1p1l08rcivalhd/waedenswil.csv?rlkey=guguxngv6xign2w6al58861bt&dl=0'
wget -q -O "$DIR/cache/oberrieden.csv" 'https://www.dropbox.com/scl/fi/vhwuyic1wov3gfypuxyhd/oberrieden.csv?rlkey=84gjhc6ywcbukto53qlpaal3k&dl=0'
wget -q -O "$DIR/cache/thalwil.csv" 'https://www.dropbox.com/scl/fi/c4y2i3wivweruxsoo6l1i/thalwil.csv?rlkey=8r5qncps4tjrzlwtnusxyyqss&dl=0'

wget -q -O "$DIR/cache/uster.csv" 'https://www.dropbox.com/scl/fi/xojexe7opl5cn3ldr8tz7/uster.csv?rlkey=jctjkufstgpu6pdastdzwa9ip&dl=0'

wget -q -O "$DIR/cache/duebendorf.csv" 'https://www.dropbox.com/scl/fi/tw95ir80buhtcwjruatpy/duebendorf.csv?rlkey=vb07z0ozvqytd7wzvpeh3sbko&dl=0'

wget -q -O "$DIR/cache/wetzikon.csv" 'https://www.dropbox.com/scl/fi/j9de8ij8s7jzjn2ik8zp6/wetzikon.csv?rlkey=bx1ou5eam9c1b6js4029sxsyk&dl=0'

wget -q -O "$DIR/cache/winterthur.csv" 'https://www.dropbox.com/scl/fi/3dlf9gad3fa0in7febaql/winterthur.csv?rlkey=2s7i3zzeestzakiagy3lh0vse&dl=0'

wget -q -O "$DIR/cache/gossau-zh.csv" 'https://www.dropbox.com/scl/fi/80jhlprsvp8jodht1mmj0/gossau-zh.csv?rlkey=ma0lb17gaddqv4cnfoowpc629&dl=0'

