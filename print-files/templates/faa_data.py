"""Fetch current-cycle FAA airport diagram PDF (d-TPP) and OurAirports data (public domain). Cached in ./cache."""
import os, re, sys, time, urllib.request, datetime
import xml.etree.ElementTree as ET
HERE=os.path.dirname(os.path.abspath(__file__)); CACHE=os.path.join(HERE,'cache'); os.makedirs(CACHE,exist_ok=True)
UA={'User-Agent':'Mozilla/5.0 (aviation-merch template; contact: owner)'}
LANDING='https://www.faa.gov/air_traffic/flight_info/aeronav/digital_products/dtpp/search/'
def _get(url,dest=None,rng=None,timeout=90):
    req=urllib.request.Request(url,headers=dict(UA,**({'Range':rng} if rng else {})))
    data=urllib.request.urlopen(req,timeout=timeout).read()
    if dest: open(dest,'wb').write(data)
    return data
def current_cycle(now=None):
    """Find the d-TPP cycle whose effective window contains `now` (UTC) from the FAA search landing page + metafile headers."""
    now=now or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    html=_get(LANDING).decode('utf8','replace')
    cycles=sorted(set(re.findall(r'd-tpp/(\d{4})/xml_data/d-tpp_Metafile\.xml',html)))
    for c in cycles:
        head=_get(f'https://aeronav.faa.gov/d-tpp/{c}/xml_data/d-tpp_Metafile.xml',rng='bytes=0-400').decode('utf8','replace')
        m=re.search(r'from_edate="[^"]*?(\d\d/\d\d/\d\d)" to_edate="[^"]*?(\d\d/\d\d/\d\d)"',head)
        if not m: continue
        f=datetime.datetime.strptime(m.group(1),'%m/%d/%y'); t=datetime.datetime.strptime(m.group(2),'%m/%d/%y')
        if f<=now<t+datetime.timedelta(hours=9): return c,m.group(1),m.group(2)
    raise RuntimeError(f'no d-TPP cycle on the FAA landing page covers today ({now:%Y-%m-%d}); cycles seen: {cycles}')
def metafile(cycle):
    p=os.path.join(CACHE,f'd-tpp_Metafile_{cycle}.xml')
    if not os.path.exists(p): _get(f'https://aeronav.faa.gov/d-tpp/{cycle}/xml_data/d-tpp_Metafile.xml',p,timeout=300)
    return p
def find_apd(ident,cycle):
    """-> (pdf_name, airport_name_in_faa_file, apt_ident, icao) for the airport diagram (chart_code APD), or None."""
    ident=ident.upper()
    for ev,el in ET.iterparse(metafile(cycle),events=('end',)):
        if el.tag=='airport_name':
            ids={el.get('apt_ident','').upper(),el.get('icao_ident','').upper()}
            if ident in ids:
                for r in el.findall('record'):
                    if r.findtext('chart_code')=='APD':
                        return r.findtext('pdf_name'),el.get('ID'),el.get('apt_ident'),el.get('icao_ident')
                return None
            el.clear()
    return None
def download_apd(ident):
    cycle,f,t=current_cycle()
    hit=find_apd(ident,cycle)
    if not hit: raise LookupError(f'No FAA airport diagram (APD) for "{ident}" in d-TPP cycle {cycle}. Check the identifier (e.g. KOSH or OSH); not every airport has a diagram.')
    pdf,name,apt,icao=hit
    url=f'https://aeronav.faa.gov/d-tpp/{cycle}/{pdf}'
    p=os.path.join(CACHE,f'{cycle}_{pdf}')
    if not os.path.exists(p): _get(url,p)
    return dict(path=p,url=url,cycle=cycle,valid=f'{f}-{t}',faa_name=name,apt=apt,icao=icao)
def ourairports(csv_name):
    url=f'https://davidmegginson.github.io/ourairports-data/{csv_name}'
    p=os.path.join(CACHE,csv_name)
    if not os.path.exists(p): _get(url,p,timeout=180)
    return p
def airport_info(ident):
    import csv
    ident=ident.upper(); ap=None
    for r in csv.DictReader(open(ourairports('airports.csv'),encoding='utf8')):
        if ident in (r['ident'].upper(),r['gps_code'].upper(),r['local_code'].upper(),r['icao_code'].upper(),r['iata_code'].upper()) and r['iso_country']=='US':
            ap=r
            if r['ident'].upper()==ident or r['gps_code'].upper()==ident: break
    if not ap: return None
    rw=[]
    for r in csv.DictReader(open(ourairports('runways.csv'),encoding='utf8')):
        if r['airport_ident']==ap['ident'] and r['closed']=='0' and r['length_ft'] and r['le_ident'] and not r['le_ident'].startswith('H'):
            rw.append(r)
    rw.sort(key=lambda r:-float(r['length_ft']))
    return dict(ap=ap,runways=rw)
if __name__=='__main__':
    print(current_cycle())
    for i in sys.argv[1:]: print(download_apd(i))
