import os,json,re,time,threading,urllib.request as web,urllib.parse as url,concurrent.futures as cf
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
os.chdir(Path(__file__).resolve().parent)
feeds={}
for kind,names in dict(Greenhouse='nuro imc towerresearchcapital jumptrading stripe cloudflare rubrik databricks gitlab mongodb twilio okta coinbase zscaler toast groww hackerrank elastic grafanalabs canonical intercom samsara tenstorrent purestorage',Lever='sophos rackspace zoox matchgroup',Ashby='notion linear openai anthropic vanta deel remote replit',SmartRecruiters='Eurofins Experian TurnerTownsend Endava InformaGroupPlc Freshworks HitachiSolutions Syntegon SGS BoschGroup AECOM WesternDigital RenesasElectronics Wabtec Assystem Ramboll SiemensHealthineers Continental Visa').items():
 for n in names.split():
  if kind!='Ashby' or os.getenv('ASHBY'):feeds[n]=kind
rules={
'Electronics & ECE':r'embedded|silicon|vlsi|asic|fpga|chip|hardware|firmware|semiconductor|analog|electronics|soc\b|rtl\b|verification engineer|circuit|pcb|telecom|signal processing',
'Electrical & EEE':r'electrical|power system|power electronics|electric vehicle|substation|high voltage|grid|battery|inverter|switchgear',
'Mechanical':r'mechanical|hvac|thermal|piping|rotating equipment|cad\b|fluid|machin|mechatronic',
'Civil':r'civil|structural|geotech|bridge|highway|construction|bim\b|tunnel|drainage|transportation|railway',
'Chemical':r'chemical|process engineer|refinery|petro|polymer',
'AI & Data Science':r'data |machine learning|deep learning|artificial intelligence|\bai\b|\bml\b|computer vision|llm|analytics',
'Instrumentation':r'instrumentation|control systems|plc\b|scada|industrial automation',
'Automobile':r'automotive|automobile|vehicle|adas|powertrain',
'Robotics':r'robot|autonomous|mechatronic',
'Aerospace':r'aerospace|aeronaut|aircraft|avionics|propulsion',
'Biotechnology':r'biotech|biomed|bioinform|genomic|biolog',
'Industrial & Manufacturing':r'industrial|manufacturing|production engineer|quality engineer|supply chain|plant engineer|factory',
'Environmental':r'environment|water treatment|wastewater|sustainability',
'Materials & Metallurgy':r'metallurg|materials engineer|welding|corrosion',
'Computer Science & IT':r'software|developer|programmer|\bit\b|backend|frontend|front.end|back.end|cloud|devops|security engineer|cyber|full.stack|site reliability|data engineer|network engineer|platform engineer|systems engineer|\bsre\b|\bsde|database|infrastructure engineer|qa engineer|mobile engineer|android|ios\b|web engineer|python|java\b|test automation'}
def classify(t):
 return [k for k,p in rules.items() if re.search(p,t,re.I)] or (['Other engineering'] if re.search('engineer|technician|apprentice|technical intern',t,re.I) else [])
def get(u):
 with web.urlopen(u,timeout=15) as r:return json.load(r)
def fetch(n):
 k=feeds[n];rows=[]
 if k=='Greenhouse':
  for j in get(f'https://boards-api.greenhouse.io/v1/boards/{n}/jobs')['jobs']:
   rows.append((j['title'],(j.get('location') or {}).get('name'),j['absolute_url'],''))
 elif k=='Lever':
  for j in get(f'https://api.lever.co/v0/postings/{n}?mode=json'):
   c=j['categories'];rows.append((j['text'],c.get('location'),j['hostedUrl'],c.get('commitment')))
 elif k=='Ashby':
  for j in get(f'https://api.ashbyhq.com/posting-api/job-board/{n}')['jobs']:
   if j.get('isListed',True):rows.append((j['title'],j.get('location'),j['jobUrl'],j.get('employmentType')))
 else:
  for offset in range(0,1000,100):
   d=get(f'https://api.smartrecruiters.com/v1/companies/{n}/postings?country=in&limit=100&offset={offset}')
   for j in d['content']:
    l=j.get('location') or {}
    if l.get('country','').lower()=='in':rows.append((j['name'],(l.get('city') or '')+', India','https://jobs.smartrecruiters.com/'+n+'/'+j['id'],(j.get('typeOfEmployment') or {}).get('label')))
   if offset+len(d['content'])>=d['totalFound'] or not d['content']:break
 out={}
 for t,l,u,c in rows:
  b=classify(t)
  if not b or not u.startswith('https://'):continue
  internship=bool(re.search(r'\bintern(?:s|ship|ships)?\b|apprentice|co-op|trainee',t+' '+str(c),re.I))
  out[u]=[t,l or 'Unspecified',u,b,internship]
 return list(out.values())
cache=Path('boards.json')
state=json.loads(cache.read_text('utf8')) if cache.exists() else {}
busy=False
def refresh():
 global busy
 busy=True
 with cf.ThreadPoolExecutor(8) as pool:
  tasks={pool.submit(fetch,n):n for n in feeds}
  for f in cf.as_completed(tasks):
   n=tasks[f]
   try:state[n]=dict(rows=f.result(),at=int(time.time()),ok=True)
   except Exception as e:
    print(n,str(e)[:80],flush=True)
    old=state.get(n,dict(rows=[],at=0));state[n]=dict(old,ok=False)
   tmp=Path('boards.tmp');tmp.write_text(json.dumps(state),'utf8');tmp.replace(cache)
 busy=False
PORTAL_DOMAINS={
 'LinkedIn':('linkedin.com',), 'Internshala':('internshala.com',),
 'Naukri':('naukri.com',), 'Indeed':('indeed.com', 'indeed.co.in'),
 'Unstop':('unstop.com',), 'Glassdoor':('glassdoor.co.in','glassdoor.com'),
 'Foundit':('foundit.in',), 'Wellfound':('wellfound.com',),
}
def portals(now=None):
 from datetime import datetime, timezone, timedelta
 now=int(time.time()) if now is None else now
 def stamp(value):
  if not value:return 0
  parsed=datetime.fromisoformat(value)
  return int((parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone(timedelta(hours=5,minutes=30)))).timestamp())
 rows={}
 for item in json.loads(Path('openings.json').read_text('utf8')):
  try:
   source=item['source']
   u=item['url']
   parts=url.urlsplit(u)
   host=parts.hostname or ''
   if parts.scheme!='https' or parts.username or parts.password or parts.port or not parts.path.strip('/'):continue
   if not any(host==d or host.endswith('.'+d) for d in PORTAL_DOMAINS.get(source,())):continue
   # Accept original detail pages, never catalogue/index pages.
   detail={
    'LinkedIn':r'^/jobs/view/(?:[^/]+-)?[0-9]+/?$',
    'Internshala':r'^/(?:internship|job)/detail/[^/]+/?$',
    'Naukri':r'^/job-listings-[^/]+/?$',
    'Indeed':r'^/(?:viewjob|rc/clk)/?$',
    'Unstop':r'^/(?:jobs|internships)/[^/]+-[0-9]+/?$',
    'Glassdoor':r'^/job-listing/[^/]+[.]htm/?$',
    'Foundit':r'^/job/[^/]+-[0-9]+/?$',
    'Wellfound':r'^/jobs/[0-9]+(?:-[^/]+)?/?$',
   }
   if not re.match(detail[source],parts.path,re.I):continue
   query=url.parse_qs(parts.query)
   if source=='Indeed' and not re.fullmatch(r'[a-fA-F0-9]{16}',query.get('jk',[''])[0]):continue
   if source=='Glassdoor' and not (query.get('jobListingId') or query.get('jl')):continue
   keep={'Indeed':'jk','Glassdoor':'jobListingId' if query.get('jobListingId') else 'jl'}.get(source)
   canonical=url.urlunsplit(('https',host,parts.path.rstrip('/'),url.urlencode({keep:query[keep][0]}) if keep else '',''))
   found,expiry,posted=stamp(item['found']),stamp(item['expires']),stamp(item.get('posted'))
   if expiry<=now or not 0<found<=now or posted>now:continue
   t,n,l=(str(item[k]).strip() for k in ('title','company','location'))
   if not t or not n or not l or not isinstance(item['internship'],bool):continue
   branch=classify(t+' '+str(item.get('discipline','')))
   if not branch:continue
   # One record per original opening even if tracking parameters or host aliases differ.
   slug=parts.path.rstrip('/').rsplit('/',1)[-1]
   key=(source,query[keep][0] if keep else slug.rsplit('-',1)[-1] if source in ('LinkedIn','Unstop','Foundit','Naukri') else slug.split('-',1)[0] if source=='Wellfound' else slug)
   if key in rows and rows[key][6]<=found:continue
   rows[key]=[t,l,canonical,branch,item['internship'],n,found,source,expiry,posted]
  except (TypeError,ValueError,KeyError,AttributeError):continue
 print('External openings:',len(rows))
 return sorted(rows.values(),key=lambda r:(-(r[9] or r[6]),r[0].casefold()))

def publish():
 boards={n:v for n,v in state.items() if n in feeds and time.time()-v['at']<86400}
 if not any(v['ok'] and v['rows'] for v in boards.values()):
  raise RuntimeError('No fresh listings. Keeping previous deployment.')
 site=Path('site')
 site.mkdir(exist_ok=True)
 (site/'index.html').write_bytes(Path('index.html').read_bytes())
 (site/'jobs.json').write_text(json.dumps(dict(portals=portals(),updated=int(time.time()),busy=False,feeds=feeds,branches=list(rules)+['Other engineering'],boards=boards)))
if __name__=='__main__':
 refresh()
 publish()
