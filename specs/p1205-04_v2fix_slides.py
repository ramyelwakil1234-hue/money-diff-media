from playwright.sync_api import sync_playwright
css="""<style>*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1350px;background:#101418;color:#f4f1ea;font-family:Inter,sans-serif;position:relative;overflow:hidden}
.top{position:absolute;top:60px;left:84px;right:84px;display:flex;justify-content:space-between;font-family:'DejaVu Sans Mono',monospace;font-size:28px;color:#9aa3ad}
.w{position:absolute;left:84px;right:84px;top:250px}
.tag{display:inline-block;font-size:26px;font-weight:800;letter-spacing:3px;background:#ff5c5c;color:#101418;padding:6px 14px;border-radius:8px;margin-bottom:26px}
h1{font-size:72px;line-height:1.12;font-weight:800;margin-bottom:34px}
p{font-size:42px;line-height:1.4;color:#c9ccd1;margin-bottom:34px}
.row{font-family:'DejaVu Sans Mono',monospace;font-size:36px;line-height:1.55;background:#1c2229;border-left:12px solid #5a6470;border-radius:12px;padding:26px 34px;margin-bottom:28px;white-space:pre}
.red{border-left-color:#ff5c5c;background:#3a1e23}.grn{border-left-color:#3ddc97;background:#163126}
ul{list-style:none}li{font-size:40px;line-height:1.35;margin:14px 0}li:before{content:"\\2713  ";color:#3ddc97;font-weight:800}
.src{font-size:28px;color:#9aa3ad}
.f{position:absolute;left:84px;right:84px;bottom:90px;font-size:28px;color:#9aa3ad}
</style>"""
S=[
'<span class=tag>SAMPLE DATA</span><h1>Crypto transfer records: a checklist worth saving</h1><p>A transfer between your own wallets can show up as a sale. Here is what to keep before you change it.</p><div class="row red">Sample report   SALE   gain $5,000</div>',
'<h1>It starts with one row</h1><p>Sample Exchange A export:</p><div class=row>Mar 14  15:02 UTC\nWithdrawal   0.50000 BTC\nFee          0.00010 BTC</div><p class=src>All figures are sample data.</p>',
'<h1>Save the original export</h1><p>Sample report shows a $5,000 apparent gain. The receiving wallet was not imported.</p><div class="row red">Value          $15,000\nMade-up cost   $10,000\nApparent gain   $5,000</div><div class=row>IN  - nothing found -</div>',
'<h1>Save the receiving record</h1><p>Sample Wallet B export:</p><div class="row grn">Mar 14  15:31 UTC\nDeposit      0.49990 BTC</div>',
'<h1>Check the match before changing the classification</h1><p>With both records, the tool may match the transfer. Matching rules vary.</p><div class=row>OUT  0.50000 BTC  15:02\nIN   0.49990 BTC  15:31</div>',
'<h1>Evidence checklist</h1><p>Save both source rows. Confirm:</p><ul><li>Both wallets are yours</li><li>Same asset</li><li>Timestamps</li><li>Matching transaction reference, if available</li><li>Documented fee</li><li>Reconciled balance</li></ul>',
'<h1>US federal tax</h1><p>Moving crypto between wallets you own is not itself taxable.</p><p>Crypto used to pay a transfer fee is a separate disposal.</p><p class=src>Source: IRS, Frequently Asked Questions on Digital Asset Transactions, Q81 and Q97</p>',
'<h1>Which record is hardest to find?</h1><p>Tell us in the comments.</p><p class=src>Educational only, not financial or tax advice.</p>',
]
with sync_playwright() as pw:
    b=pw.chromium.launch(); g=b.new_page(viewport={"width":1080,"height":1350})
    for i,h in enumerate(S,1):
        g.set_content(css+f'<div class=top><span>MONEY DIFF</span><span>{i}/8</span></div><div class=w>{h}</div><div class=f>Sample data. Educational only, not financial or tax advice.</div>')
        g.wait_for_timeout(80); g.screenshot(path=f'p1205-04_v2fix_{i}.png')
    b.close()
