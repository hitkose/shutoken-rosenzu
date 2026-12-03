"""手順2: 駅データ.jp の CSV から首都圏の駅・路線・接続を抽出し、geo.json の線形を付けて build/data.json に出力する"""
import re,json,collections
from common import act,ln,co,edges,area,gkey
lines=sorted(edges)
# ラインカラー。駅データ.jp に色があるのは東京メトロだけなので、他は公式の色に近い値を手で入れている（要確認）
# 2026-12-03: 一部の色を日本語版 Wikipedia「日本の鉄道ラインカラー一覧」の記載値に直した（路線自身の色と判断できたものだけ）
COL={
# JR東日本・JR東海
'11301':'#F68B1E','11302':'#9ACD32','11303':'#FFD400','11304':'#FFD400','11305':'#F15A22','11306':'#80C342','11307':'#00B2E5','11308':'#1069B4',
'11309':'#009793','11311':'#0074BE','11312':'#F15A22','11313':'#FFD400','11314':'#1069B4','11315':'#F15A22','11316':'#F15A22','11317':'#A8A39D',
'11318':'#A8A39D','11319':'#F68B1E','11320':'#00B261','11321':'#00AC9A','11322':'#00AC9A','11323':'#F68B1E','11324':'#DB4028','11325':'#00B2E5',
'11326':'#C9252F','11327':'#00B261','11329':'#C56E2E','11330':'#00B5AD','11331':'#DB2027','11332':'#00B2E5','11333':'#E21F26','11343':'#91278F',
'11505':'#3F743A',
# 関東（茨城・栃木・群馬）と山梨で増えた JR
'11229':'#3333FF','11231':'#F68B1E','11334':'#339966','11335':'#0F5474','11337':'#4C9BD6','11338':'#E25822','11339':'#2E8B57',
'11340':'#880022','11341':'#FFD400','11342':'#00B3E6','11401':'#41934C','11402':'#61379D',
# 東武・西武・京成・京王・小田急・東急・京急・相鉄
'21008':'#F08300','21009':'#F08300','21010':'#0F6CC3','21011':'#0F6CC3','21012':'#0F6CC3',
'21001':'#004098','21002':'#0067C0','21003':'#F08300','21004':'#00A0DE','21005':'#0067C0','21006':'#0067C0','21007':'#46A048',
'22001':'#FF6600','22002':'#FF6600','22003':'#FF6600','22004':'#FF6600','22005':'#FF6600','22006':'#F7931E','22007':'#0099CC','22008':'#0099CC',
'22009':'#33CC66','22010':'#33CC66','22011':'#FFCC33','22012':'#FF6600',
'23001':'#0060B0','23002':'#0067C0','23003':'#0067C0','23004':'#0067C0','23005':'#0067C0','23006':'#FF8800','99329':'#0060B0',
'24001':'#DD0077','24002':'#DD0077','24003':'#DD0077','24004':'#DD0077','24005':'#DD0077','24006':'#000088','24007':'#DD0077',
'25001':'#0085CE','25002':'#0085CE','25003':'#0085CE',
'26001':'#DA0442','26002':'#009CD2','26003':'#20A288','26004':'#F18C43','26005':'#EE86A7','26006':'#AE0378','26007':'#FCC70D','26008':'#0068B7','26009':'#8A1186',
'27001':'#E5171F','27002':'#E5171F','27003':'#E5171F','27004':'#E5171F','27005':'#E5171F',
'29001':'#041452','29002':'#041452','29003':'#041452','29004':'#041452',
# 都営・その他
'99301':'#B6007A','99302':'#E85298','99303':'#0079C2','99304':'#6CBB5A','99305':'#EE86A7','99342':'#E5609B',
'11344':'#36A9E1','99306':'#F0B400','99307':'#00A6BF','99308':'#F5C400','99309':'#D80C18','99310':'#09357F','99311':'#1E9AD6','99313':'#8DC21F',
'99314':'#0062AC','99316':'#0072BC','99343':'#00A86B','99317':'#00A0DD','99320':'#008E41','99321':'#00A99D','99324':'#00A650','99325':'#E58E1A',
'99326':'#E85298','99331':'#007BC3','99332':'#F29B1C','99333':'#EC6D1B','99334':'#F6AA00','99335':'#E60012','99336':'#2F9AC9','99337':'#00418E',
'99338':'#3FB036','99339':'#D7001C','99344':'#D7001C','99340':'#00BDF2',
'99312':'#B5562E','99315':'#F5A623','99318':'#0068B7','99319':'#2CA02C','99323':'#0099CC','99327':'#2E8B57','99328':'#51BA97',
'99330':'#4BA35B','99341':'#1F5FA8','99401':'#1F4FA0','99345':'#F2C300'}
# 路線名の「(東京～熱海)」のような区間の注記は外す。外すと他の路線と同じ名前になる場合（八高線など）は残す
_short=lambda l:re.sub(r'\([^)]*～[^)]*\)','',ln[l]['line_name'])
_cnt=collections.Counter(_short(l) for l in edges)
def lname(l):
  n=_short(l)
  return n if _cnt[n]==1 else ln[l]['line_name']
used=set()
for l in lines:
  for a,b in edges[l]: used.add(a);used.add(b)
# 乗換駅のまとめ方: 駅データ.jp のグループコードが同じでも、駅名が違えば別の駅として扱う（common.gkey）
# （例: 御茶ノ水と新御茶ノ水、京成関屋と牛田）。〈〉内の副名と「ヶ/ケ」の表記ゆれは同じ名前とみなす
gm=collections.defaultdict(list)
for c in used: gm[gkey(c)].append(c)
gkeys=sorted(gm,key=lambda k:(int(k.split('|')[0]),min(int(c) for c in gm[k])))
gidx={g:i for i,g in enumerate(gkeys)}
# 駅の位置は、線路上の位置（geom.py の build/anchor.json）があればそれを使う。なければ駅データ.jp の座標
ANC=json.load(open('build/anchor.json',encoding='utf-8'))
pos=lambda c:ANC.get(c) or [float(act[c]['lat']),float(act[c]['lon'])]
G=[]
for g in gkeys:
  mem=sorted(gm[g]);nm=collections.Counter(act[c]['station_name'] for c in mem)
  s0=act[min(mem,key=lambda c:(-nm[act[c]['station_name']],len(act[c]['station_name']),int(c)))]  # 最も多い表記、同数なら短い表記
  ws=[area(act[c]) for c in mem];w=next((x for x in ws if x),'')
  G.append({'n':s0['station_name'],'w':w,'la':round(sum(pos(c)[0] for c in mem)/len(mem),5),'lo':round(sum(pos(c)[1] for c in mem)/len(mem),5),'l':[],'o':0 if w else 1})
L=[]
GEO=json.load(open('build/geo.json',encoding='utf-8'))
for li,l in enumerate(lines):
  cs=sorted({c for e in edges[l] for c in e},key=lambda c:(int(act[c]['e_sort'] or c),int(c)))
  ix={c:i for i,c in enumerate(cs)}
  L.append({'n':lname(l),'c':('#'+ln[l]['line_color_c']) if ln[l]['line_color_c'] else COL.get(l,'#888888'),'co':co[ln[l]['company_cd']]['company_name'],
    's':[[gidx[gkey(c)],round(pos(c)[0],5),round(pos(c)[1],5)] for c in cs],'e':[[ix[a],ix[b]] for a,b in edges[l]],'g':[[v for p in GEO[f'{l}|{a}|{b}'] for v in p] if f'{l}|{a}|{b}' in GEO else 0 for a,b in edges[l]]})
  for c in cs:
    gl=G[gidx[gkey(c)]]['l']
    if li not in gl: gl.append(li)
d={'L':L,'G':G}
s=json.dumps(d,ensure_ascii=False,separators=(',',':'))
open('build/data.json','w',encoding='utf-8').write(s)
print(len(G),sum(1-g['o'] for g in G),len(s))
