"""Extract public role-based business addresses from an explicitly reviewed page."""
import re, ipaddress, socket
from urllib.parse import urlsplit
import requests

def public_emails(url):
    u=urlsplit(url)
    if u.scheme!='https' or not u.hostname or u.username or u.password or u.port not in (None,443):
        raise ValueError('Use a public HTTPS business contact page')
    if any(not ipaddress.ip_address(x[4][0]).is_global for x in socket.getaddrinfo(u.hostname,443)):
        raise ValueError('Private addresses are not allowed')
    with requests.get(url,timeout=12,allow_redirects=False,stream=True,headers={'User-Agent':'ExportConnect contact research'}) as r:
        if r.status_code!=200: raise ValueError('Page unavailable; enter contact manually')
        if 'text/html' not in r.headers.get('Content-Type',''): raise ValueError('Expected HTML page')
        data=b''
        for chunk in r.iter_content(8192):
            data+=chunk
            if len(data)>1000000: break
    return sorted(set(x.lower() for x in re.findall(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}',data.decode('utf-8','replace')) if x.split('@')[0].lower() in {'info','sales','contact','hello','support','office','wholesale','orders','enquiries','inquiries','business'}))
