# 從 doc/10_calendar.md 和 doc/cold/calendar_future.md 產生「排程總覽.html」（只留本機，不進 git）。重跑就會更新：python -X utf8 排程總覽_產生.py
import json, os, re
os.chdir(os.path.dirname(os.path.abspath(__file__)))
t = '\n'.join(open(p, encoding='utf8').read().replace('\r\n', '\n') for p in ('doc/10_calendar.md', 'doc/cold/calendar_future.md'))
out = []
for b in re.split(r'\n(?=- \[C\d+\]|## )', t):
    m = re.match(r'- \[C(\d+)\] ([^|]+)\|([^|]+)\|(.*)', b)
    if not m or not re.match(r'\d{4}', m[2].strip()): continue
    d = m[2].strip(); y = int(d[:4]); mo = re.match(r'\d{4}/(\d+)(?:/(\d+))?', d)
    k = (y, int(mo[1]) if mo else 0, int(mo[2]) if mo and mo[2] else (5 if '上' in d else 15 if '中' in d else 25 if '下' in d or '底' in d else 0))
    title = re.sub(r'\s*\|[^|]*$', '', m[4]).strip()
    kids = [re.match(r'\s*\[([^\]]+)\]\s*(.*)', l) for l in b.split('\n')[1:] if l.strip().startswith('[')]
    kids = [[x[1], x[2]] for x in kids if x]
    who = '番外' if '番外' in title else '別處' if '同時・別處' in title else 'Idalie' if '〔Idalie' in title else 'Ellery' if '〔Ellery' in title else '一起'
    out.append(dict(c=int(m[1]), d=d, y=y, k=k, t=title.replace('★', '').strip(), who=who, star='★【' in title or '重頭戲' in b, hard='硬' in m[3], kids=kids))
out.sort(key=lambda e: (e['k'], e['c']))
H = '''<!DOCTYPE html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>排程總覽</title>
<style>
:root{color-scheme:light dark;--bg:light-dark(#f6f5f1,#16181c);--card:light-dark(#fff,#1f2228);--ink:light-dark(#22252b,#e6e4de);--sub:light-dark(#666b75,#9a9fa9);--line:light-dark(#dddad2,#343840);--acc:light-dark(#1f5c57,#7cc4bb);--star:light-dark(#9a5b00,#e6b35c)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 "Microsoft JhengHei UI","Noto Sans TC",sans-serif}
header{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:12px 16px;z-index:1}
.w{max-width:860px;margin:auto}.f{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
input[type=search]{flex:1 1 220px}input[type=search],select{font:inherit;padding:6px 10px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--ink)}
label{display:flex;gap:5px;align-items:center}#n{color:var(--sub);font-size:14px;margin-top:6px}
main{padding:0 16px 60px}h2{font-size:20px;margin:28px 0 8px}
details{background:var(--card);border:1px solid var(--line);border-radius:6px;margin:6px 0}
summary{cursor:pointer;padding:9px 12px;display:grid;grid-template-columns:118px 1fr;gap:4px 12px;list-style:none}summary::-webkit-details-marker{display:none}
summary:focus-visible{outline:2px solid var(--acc)}.d{color:var(--sub);font-size:14px;padding-top:2px}.s{color:var(--star);font-weight:700}
.b{padding:4px 14px 12px;border-top:1px solid var(--line)}.b p{margin:8px 0;overflow-wrap:anywhere}.b b{color:var(--acc);margin-right:6px}.m{color:var(--sub);font-size:14px}
@media(max-width:560px){summary{grid-template-columns:1fr}}
</style><header><div class="w"><div class="f"><input type="search" id="q" placeholder="搜尋，例如 Teddy、開車、三週年" aria-label="搜尋"><select id="y" aria-label="年份"></select>
<select id="r" aria-label="階段"><option value="">全部階段</option><option value="a">學校（到大戰前）</option><option value="b">戰後</option></select><select id="p" aria-label="視角"><option value="">所有視角</option><option value="Ellery">Ellery 段</option><option value="Idalie">Idalie 段</option><option value="一起">沒標視角（多半兩人一起）</option><option value="番外">番外</option><option value="別處">同時・別處</option></select>
<label><input type="checkbox" id="s">只看重頭戲</label><label><input type="checkbox" id="w">只看這次新排的（C1737 起）</label></div><div id="n"></div></div></header><main class="w" id="m"></main>
<script>
const D=__DATA__,$=i=>document.getElementById(i),E=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
$('y').append(new Option('所有年份',''),...[...new Set(D.map(e=>e.y))].map(y=>new Option(y+' 年',y)));
const L=k=>/^b/.test(k)?'演什麼':/^守/.test(k)?'注意':/^參/.test(k)?'出處':'備註';
function go(){const q=$('q').value.trim().toLowerCase(),y=$('y').value,p=$('p').value,s=$('s').checked,w=$('w').checked,z=$('r').value;
const r=D.filter(e=>(!y||e.y==y)&&(!z||e.r==z)&&(!p||e.who==p)&&(!s||e.star)&&(!w||e.n)&&(!q||(e.d+e.t+e.kids.map(k=>k[1]).join('')+'c'+e.c).toLowerCase().includes(q)));
$('n').textContent=`${r.length} 場，★ 是重頭戲，點一下看細節`;const m=$('m');m.textContent='';let c=0;
for(const e of r){if(e.y!=c){c=e.y;m.append(E('h2','',c+' 年'))}const d=E('details'),u=E('summary');u.append(E('span','d',e.d.replace(/^\\d{4}\\/?/,'')||'整年'));const t=E('span');if(e.star)t.append(E('span','s','★ '));t.append(e.t);u.append(t);d.append(u);
d.addEventListener('toggle',()=>{if(d.children.length>1)return;const b=E('div','b');for(const[k,x]of e.kids){const o=E('p',L(k)=='演什麼'?'':'m');o.append(E('b','',L(k)),x);b.append(o)}b.append(E('p','m','編號 C'+e.c+(e.hard?'・日期固定':'・日期可以挪')));d.append(b)});m.append(d)}}
for(const i of['q','y','r','p','s','w'])$(i).addEventListener('input',go);go();
</script></html>'''
new = {int(x) for x in re.findall(r'^- C(\d+)｜', open('doc/_ids.md', encoding='utf8').read(), re.M) if int(x) >= 1737}
for e in out: e['n'] = e['c'] in new; e['r'] = 'a' if e['k'] < (1998, 5, 2) else 'b'; del e['k']
open('排程總覽.html', 'w', encoding='utf8').write(H.replace('__DATA__', json.dumps(out, ensure_ascii=False).replace('</', '<\\/')))
print(len(out), '場；重頭戲', sum(e['star'] for e in out), '；這次新排', sum(e['n'] for e in out))
