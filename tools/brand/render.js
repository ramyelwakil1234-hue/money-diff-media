const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const out='/mnt/user-data/outputs/';
const jobs=[['xbanner',1500,500,'Money_Diff_X_banner_v3.png'],['ytbanner',2560,1440,'Money_Diff_YouTube_banner_v3.png']];
for(const [v,w,h,f] of jobs){const p=await b.newPage({viewport:{width:w,height:h}});
await p.goto(`file:///home/claude/money-diff-media/tools/brand/brand.html?v=${v}&w=${w}&h=${h}`);await p.waitForTimeout(400);
await p.screenshot({path:out+f});await p.close();}
await b.close();})();
