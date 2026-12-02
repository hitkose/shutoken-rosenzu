"""geom.py と build.py で共通の処理: 対象範囲（首都圏＝関東地方の1都6県と山梨県）の判定と、使う駅・区間の抽出"""
import csv,re,collections
RAW='data/raw/'
# 駅データ.jp の pref_cd（0を付けない数字）
PREFS={'8':'茨城県','9':'栃木県','10':'群馬県','11':'埼玉県','12':'千葉県','13':'東京都','14':'神奈川県','19':'山梨県'}
# 国土数値情報から線路を読む範囲（隣の県の1駅ぶんを含む余裕を持たせる）
BBOX=(137.9,34.7,141.1,37.5)

st=list(csv.DictReader(open(RAW+'station.csv',encoding='utf-8-sig')))
ln={r['line_cd']:r for r in csv.DictReader(open(RAW+'line.csv',encoding='utf-8-sig'))}
co={r['company_cd']:r for r in csv.DictReader(open(RAW+'company.csv',encoding='utf-8-sig'))}
jn=list(csv.DictReader(open(RAW+'join.csv',encoding='utf-8-sig')))
# 新幹線は駅データ.jp の無料版にないので、国土数値情報から作って足す（scripts/shinkansen.py）
from shinkansen import extend as _sk
_sk(st,ln,jn)
act={s['station_cd']:s for s in st if s['e_status']=='0'}

PREF_RE=re.compile(r'^(東京都|埼玉県|千葉県|神奈川県|茨城県|栃木県|群馬県|山梨県)')
WARD=re.compile(r'(千代田区|中央区|港区|新宿区|文京区|台東区|墨田区|江東区|品川区|目黒区|大田区|世田谷区|渋谷区|中野区|杉並区|豊島区|北区|荒川区|板橋区|練馬区|足立区|葛飾区|江戸川区)')
SEIREI=('さいたま市','千葉市','横浜市','川崎市','相模原市')
def area(s):
  """首都圏内の駅なら市区町村名（23区は区名、政令市は「横浜市西区」のように区まで、町村は郡を省く）。範囲外なら None
  判定の順: 23区 → 郡のある住所（町村）→ 市 → それ以外。「武蔵村山市」「東村山市」を町村と取り違えないよう、市を町村より先に見る"""
  if s['pref_cd'] not in PREFS: return None
  a=PREF_RE.sub('',s['address'] or '')
  if s['pref_cd']=='13':
    m=WARD.match(a)
    if m: return m.group(1)
  m=re.match(r'[^市区町村]+?郡(.+?[町村])',a)
  if m: return m.group(1)
  m=re.match(r'(.+?市)',a)
  if m:
    c=m.group(1)
    if c in SEIREI:
      k=re.match(r'(.+?区)',a[len(c):])
      if k: return c+k.group(1)
    return c
  m=re.match(r'(.+?[町村])',a)
  if m: return m.group(1)
  return PREFS[s['pref_cd']]

inr={k for k,s in act.items() if s['pref_cd'] in PREFS}
# 除外する路線: 11328 JR成田エクスプレス（列車名で、線路は他の路線と同じ）
EXCL={'11328'}
# 他の路線と同じ線路を走る重複データ。他の路線にない駅を含む区間だけ残す
# 11311 JR中央本線(東京～塩尻): 東京～高尾は中央線(快速)と同じ。高尾～相模湖～藤野などだけ残す
DEDUP={'11311'}

def norm(n): return re.sub(r'[〈（(].*?[〉）)]','',n).replace('ヶ','ケ').strip()
def gkey(c): return act[c]['station_g_cd']+'|'+norm(act[c]['station_name'])

edges=collections.defaultdict(list)
for j in jn:
  a,b,l=j['station_cd1'],j['station_cd2'],j['line_cd']
  if l in EXCL or a not in act or b not in act: continue
  if a in inr or b in inr: edges[l].append((a,b))
# 両端の駅がどちらも他の路線にもある区間は落とす（快速の停車駅どうしを結ぶ「東京～四ツ谷」なども含めて）
_other={gkey(c) for l,es in edges.items() if l not in DEDUP for e in es for c in e}
for l in DEDUP:
  if l in edges: edges[l]=[(a,b) for a,b in edges[l] if not (gkey(a) in _other and gkey(b) in _other)]
  if l in edges and not edges[l]: del edges[l]
