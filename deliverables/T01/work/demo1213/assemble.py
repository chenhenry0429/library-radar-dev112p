from pathlib import Path
import json,html,re
w=Path(__file__).resolve().parent
out=w.parents[1]/'outputs'
old=out/'T01_无雷达彩排'
ui=w/'pr19'/'A_stone140_应用与业务'/'live_viewer'
def read(p):return p.read_text(encoding='utf-8-sig')
data=read(w/'snapshot.json')
assert len(json.loads(data))==14
post=read(ui/'posture.html').replace('<link rel="stylesheet" href="/posture.css">','<style>'+read(ui/'posture.css')+'</style>').replace('<script defer src="/posture.js"></script>','')
post=post.replace('</body>','<script>const offlineData='+data+'; const fetch=async url=>({ok:!!offlineData[url],json:async()=>offlineData[url]});\n'+read(ui/'posture.js')+'</script></body>')
stand=post.replace('<main>','<main><p style="margin-bottom:12px;color:#b2c7dd">T01 离线复核　/　PR #19　cbbe1de　/　12 组录制的本地计算快照，无需连接雷达</p>')
(out/'T01_坐姿复核与模拟提醒.html').write_text(stand,encoding='utf8')
occ=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+read(old/m[1])+'</script>',read(old/'index.html'))
occ+='''<style>
header,#import-panel,footer,.cards,.history,#workspace>.panel,.controls,.scrub,.ticks,.meta,#workspace>.layout .panel:nth-child(2) h2,.facts>*:nth-child(n+9){display:none!important}
body{background:#080d18;overflow:hidden}main{width:1280px;max-width:none;padding:0!important}
#workspace{display:flex;flex-direction:column}
#workspace>.panel:has(#seatTile){display:block!important;order:-1}
.panel{padding:24px 32px}.seat-overview{grid-template-columns:530px 1fr;gap:38px;align-items:center;margin-top:14px}
#seatTile{min-height:128px;flex-wrap:nowrap;padding:12px 26px;gap:32px}#seatState{font-size:45px}#seatName{font-size:23px}#seatAvailability,.muted,.scope-note,.badge,.seat-summary{font-size:18px}
#recordStatus{font-size:15px}.seat-summary b{font-size:25px}h2,.section-head h2{font-size:22px}
.layout{grid-template-columns:1.25fr 1fr} .layout .panel{height:292px}
.time{margin-top:16px;font-size:60px}.time small{font-size:22px}.legend,.legend span{font-size:18px}.legend{margin-top:16px}.track{height:28px}
.facts{font-size:17px;gap:3px 13px;grid-template-columns:115px 1fr}.facts dd{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#remaining{font-weight:bold;font-size:22px}#noticeTitle{font-size:23px}#noticeBody{font-size:17px}.notice{margin-top:0}
</style>'''
post+='''<style>main{max-width:1260px;padding:0 10px}header{height:50px}h1{font-size:23px}section{margin-top:10px;padding:18px 26px}h2{margin:3px 0;font-size:38px}
p,span,.legend,#origin,select,button,output{font-size:19px}#review{margin-top:12px}#review h3{margin:8px 0 2px;font-size:20px}#review ul{margin:3px 0 9px;line-height:1.45;font-size:17px;display:grid;grid-template-columns:2fr 1fr}
#summary{margin-top:3px}.details strong{font-size:26px}#stream-counts{margin-top:8px}
#review p{line-height:1.45}#player{padding-top:24px}.row strong{font-size:20px}#message.alert{color:#ff83ac}
#player .controls{display:none}.legend{margin-bottom:10px}#review p{font-size:18px}
</style>'''
template=read(w/'stage.html')
for k,v in [('OCC',occ),('POSE',post)]:template=template.replace(k+'_DOC',html.escape(v,quote=True))
(out/'T01_Demo自动彩排.html').write_text(template,encoding='utf8')

