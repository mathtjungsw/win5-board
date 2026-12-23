import json,re,time,requests,threading,sys,os
from pathlib import Path
from datetime import datetime,timedelta,timezone
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from bs4 import BeautifulSoup
root=Path(__file__).resolve().parent
kst=timezone(timedelta(hours=9))
names=['Toronto Raptors at Washington Wizards','Detroit Pistons at Oklahoma City Thunder','Dallas Mavericks at Golden State Warriors','고양 소노|대구 한국가스공사','Detroit Pistons at Atlanta Hawks','Charlotte Hornets at Orlando Magic','Cleveland Cavaliers at Washington Wizards','Portland Trail Blazers at Boston Celtics','Houston Rockets at Philadelphia 76ers','Toronto Raptors at Memphis Grizzlies','Indiana Pacers at Phoenix Suns','Denver Nuggets at Los Angeles Lakers','부산 KCC|원주 DB','수원 KT|안양 정관장']
cache=root/'site/data.json'
data=json.loads(cache.read_text(encoding='utf8'))
try:
 old=requests.get('https://mathtjungsw.github.io/win5-board/data.json',timeout=8).json()
 if old['codes']==data['codes'] and len(old['rows'])==14:data=old
except (requests.RequestException,ValueError,KeyError):pass
rows=data['rows']
lock=threading.Lock()
last=0
def refresh():
 global last
 with lock:
  if time.time()-last<60:return
  pages={}
  for i,r in enumerate(rows):
   start=datetime.fromisoformat(r['start'])
   if datetime.now(kst)<start or r['state']=='종료':continue
   name=names[i]
   nba='|' not in name
   url='https://www.hoop-fusion.com/games/'+str((start-timedelta(hours=14)).date()) if nba else 'https://statgg.com/ko/kbl/matches/S49G01N'+str({3:112,12:113,13:114}[i])
   r.update(url=url,stale=True)
   try:
    if url not in pages:
     pages[url]=''
     res=requests.get(url,timeout=6)
     res.raise_for_status()
     pages[url]=BeautifulSoup(res.content,'html.parser').get_text(' ',strip=True)
    s=pages[url]
    if nba:
     m=re.search(re.escape(name)+r' (\d+) [–-] (\d+) (Final|Live)(.{0,25})',s)
     if not m:continue
     a,h=map(int,m.groups()[:2]);end=m[3]=='Final'
     clock=re.search(r'Q\d \d+:\d\d',m[4])
    else:
     H,A=map(re.escape,name.split('|'))
     m=re.search(H+r' (\d+) [-–] (\d+) '+A+' 경기 결과',s)
     end=bool(m);clock=None
     m=m or re.search('HOME '+H+r' (\d+) vs AWAY '+A+r' (\d+)',s)
     if not m:continue
     h,a=map(int,m.groups())
    if end and h==a:continue
    r.update(h=h,a=a,state='종료' if end else '진행',clock=clock[0] if clock else '',seen=datetime.now(kst).strftime('%m/%d %H:%M'),stale=False)
   except requests.RequestException:pass
  last=time.time()
  tmp=cache.with_suffix('.tmp')
  tmp.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
  os.replace(tmp,cache)
refresh()
