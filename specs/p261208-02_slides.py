# P261208-02 Instagram carousel, 7 slides, 1080x1350. Run from media/2026-12-08.
from playwright.sync_api import sync_playwright
css="""<style>*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1350px;background:#101418;color:#f4f1ea;font-family:Inter,sans-serif;position:relative;overflow:hidden}
.top{position:absolute;top:60px;left:84px;right:84px;display:flex;justify-content:space-between;font-family:'DejaVu Sans Mono',monospace;font-size:28px;color:#9aa3ad}
.w{position:absolute;left:84px;right:84px;top:220px}
.tag{display:inline-block;font-size:26px;font-weight:800;letter-spacing:3px;background:#ff5c5c;color:#101418;padding:6px 14px;border-radius:8px;margin-bottom:26px}
.tg{background:#3ddc97}
h1{font-size:84px;line-height:1.12;font-weight:800;margin-bottom:34px}
p{font-size:50px;line-height:1.4;color:#c9ccd1;margin-bottom:30px}
.q{font-size:50px;line-height:1.4;border-left:10px solid #3ddc97;padding:8px 0 8px 30px;margin-bottom:30px}
.row{font-family:'DejaVu Sans Mono',monospace;font-size:37px;line-height:1.55;background:#1c2229;border-left:12px solid #5a6470;border-radius:12px;padding:22px 30px;margin-bottom:24px;white-space:pre}
.red{border-left-color:#ff5c5c;background:#3a1e23}.grn{border-left-color:#3ddc97;background:#163126}
ul{list-style:none}li{font-size:50px;line-height:1.35;margin:14px 0}li:before{content:"\\2713  ";color:#3ddc97;font-weight:800}
.src{font-size:32px;color:#9aa3ad;line-height:1.4}
.f{position:absolute;left:84px;right:84px;bottom:80px;font-size:28px;color:#9aa3ad}
</style>"""
S=[
'<span class=tag>IRS DATE · DEC 31, 2026</span><h1>A crypto records rule has a Dec 31, 2026 end date.</h1><p>IRS Notice 2026-20, in plain words. Swipe.</p>',
'<h1>What the notice does</h1><p>It extends a temporary IRS relief from Notice 2025-7 for one more year.</p><div class="row grn">Relief period\nJan 1, 2025 to Dec 31, 2026</div><p class=src>Source: IRS Notice 2026-20, irs.gov/pub/irs-drop/n-26-20.pdf</p>',
'<h1>What it lets you do</h1><p>For crypto held with a broker, you can pick which units you sold using your own books and records.</p><div class=q>The record has to exist no later than the time of the sale.</div><p class=src>Source: IRS Notice 2026-20</p>',
'<h1>What the record needs</h1><p>Enough to tell the basis and holding period of the units you picked.</p><ul><li>Purchase date and time</li><li>Or purchase price</li><li>Logged before the sale</li></ul><p class=src>Examples from IRS Notice 2026-20</p>',
'<span class=tag>SAMPLE DATA</span><h1>What a sample log looks like</h1><div class=row>Lot 1  bought 2024-03-02  0.20 BTC\nLot 2  bought 2025-11-10  0.20 BTC</div><div class="row grn">2026-12-04 09:58  log entry:\nsell 0.10 BTC from Lot 2</div><div class=row>2026-12-04 10:05  sale 0.10 BTC</div><p class=src>Illustration of a record only, not a recommendation of which lot to pick.</p>',
'<h1>What it does not change</h1><p>Brokers still report gross proceeds on Form 1099-DA.</p><div class="row red">Broker\'s basis and dates\nmay not match your records</div><p class=src>IRS Notice 2026-20 says broker-reported acquisition date and basis for 2026 may not match. It does not cover crypto you hold yourself, outside a broker.</p>',
'<h1>Does your log show which units you sold, and when you logged it?</h1><p>Tell us in the comments.</p><p class=src>Educational only, not financial or tax advice. US federal rules as of Dec 7, 2026.</p>',
]
with sync_playwright() as pw:
    b=pw.chromium.launch(); g=b.new_page(viewport={"width":1080,"height":1350})
    for i,h in enumerate(S,1):
        g.set_content(css+f'<div class=top><span>MONEY DIFF</span><span>{i}/7</span></div><div class=w>{h}</div><div class=f>Sample data. Educational only, not financial or tax advice.</div>')
        g.wait_for_timeout(80); g.screenshot(path=f'p261208-02_{i}.png')
    b.close()
