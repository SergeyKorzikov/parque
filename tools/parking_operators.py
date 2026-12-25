"""Review direct operator-reported availability separately from camera occupancy.

A1's public booking pages report inventory, not validated physical observations.
The result is an intake audit, never a map availability row.
"""
from bs4 import BeautifulSoup
from urllib.parse import urlsplit
import re

def a1_inventory(page,html):
    path=urlsplit(page).path
    expected=re.fullmatch(r'/parking/(\d+)/',path)
    if not expected or urlsplit(page).hostname!='a1park.com':return {'status':'unrecognized'}
    text=BeautifulSoup(html,'html.parser').get_text(' ',strip=True)
    m=re.search(r'СВОБОДНЫХ МЕСТ\s*(\d+)\s*ВСЕГО МЕСТ\s*(\d+)\s*НОМЕР ПАРКОВКИ\s*(\d+)',text,re.I)
    if not m or m.group(3)!=expected[1]:return {'status':'not-matched'}
    available,total=map(int,[m[1],m[2]])
    if total<1 or available>total:return {'status':'invalid-count'}
    return {'status':'inventory-only','available':available,'total':total,
            'observed_at':None,'map_availability':'unknown'}
