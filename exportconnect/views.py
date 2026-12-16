import os,csv,io,hashlib,base64
from email.message import EmailMessage
import requests
from django.shortcuts import render,redirect
from django.http import HttpResponse
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from .models import Buyer,History
from .research import public_emails
from django.db.models import Count
FIELDS=['company','name','product','country','state','city','email','phone','website','source','category']
def add(data):
    d={k:str(data.get(k) or '').strip() for k in FIELDS}; d['email']=d['email'].lower()
    if not d['company']: return False
    if any(len(d[k])>Buyer._meta.get_field(k).max_length for k in FIELDS): raise ValueError('A field exceeds its maximum length')
    if d['email'] and Buyer.objects.filter(email__iexact=d['email']).exists(): return False
    key=hashlib.sha256('|'.join(d[k].lower() for k in ['company','country','state','city']).encode()).hexdigest()
    status='Missing'
    if d['email']:
        try: validate_email(d['email']); status='Format valid'
        except ValidationError: status='Invalid'
    return Buyer.objects.get_or_create(key=key,defaults={**d,'validation':status})[1]
def home(request):
    msg=''
    if request.method=='POST':
        p=request.POST; action=p.get('action')
        try:
            if action=='add': msg='Buyer added' if add(p) else 'Duplicate or missing company skipped'
            elif action=='import':
                rows=csv.DictReader(io.StringIO(request.FILES['csv'].read().decode('utf-8-sig'))); n=sum(add(r) for r in rows); msg=f'{n} new buyers imported'
            elif action=='discover':
                key=os.environ['GOOGLE_PLACES_API_KEY']; query=' '.join(p.get(k,'') for k in ['product','category','city','state','country'])
                r=requests.post('https://places.googleapis.com/v1/places:searchText',headers={'X-Goog-Api-Key':key,'X-Goog-FieldMask':'places.displayName,places.websiteUri,places.internationalPhoneNumber,places.primaryType'},json={'textQuery':query},timeout=30); r.raise_for_status()
                n=0
                for place in r.json().get('places',[]):
                    n+=add({**{k:p.get(k,'') for k in ['product','country','state','city']},'company':place.get('displayName',{}).get('text',''),'website':place.get('websiteUri',''),'phone':place.get('internationalPhoneNumber',''),'category':place.get('primaryType',''),'source':'Google Places API'})
                msg=f'{n} new buyers saved. Places does not supply emails; research business contact pages manually.'
            elif action=='extract':
                b=Buyer.objects.get(pk=p['buyer']); addresses=public_emails(p['page'])
                msg='Public business addresses found (review before saving): '+(', '.join(addresses) or 'None found')
            elif action=='classify_manual':
                b=Buyer.objects.get(pk=p['buyer']); label=p.get('label')
                if label not in ['Business','Individual','Uncertain']: raise ValueError('Invalid classification')
                b.classification=label; b.save(); msg='Reviewed classification saved'
            elif action=='classify':
                b=Buyer.objects.get(pk=p['buyer']); key=os.environ['GEMINI_API_KEY']; model=os.getenv('GEMINI_MODEL','gemini-2.5-flash')
                r=requests.post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',headers={'x-goog-api-key':key},json={'contents':[{'parts':[{'text':f'Classify this prospect as Business, Individual, or Uncertain. Return only one label. Company: {b.company}; category: {b.category}; website: {b.website}'}]}]},timeout=30); r.raise_for_status(); label=r.json()['candidates'][0]['content']['parts'][0]['text'].strip(); b.classification=label if label in ['Business','Individual','Uncertain'] else 'Uncertain'; b.save(); msg='Classification saved'
            elif action=='send':
                b=Buyer.objects.get(pk=p['buyer'])
                if b.validation!='Format valid' or not p.get('approved'): raise ValueError('Valid email format and explicit approval required')
                if History.objects.filter(buyer=b,status='Sent').exists(): raise ValueError('Already contacted; duplicate outreach blocked')
                from google.oauth2.credentials import Credentials
                from googleapiclient.discovery import build
                creds=Credentials.from_authorized_user_file('gmail_token.json',['https://www.googleapis.com/auth/gmail.send'])
                m=EmailMessage(); m['To']=b.email; m['Subject']=p['subject']; m.set_content(p['message']); f=request.FILES.get('pdf')
                if f:
                    content=f.read();
                    if not content.startswith(b'%PDF-') or len(content)>10*1024*1024: raise ValueError('Choose a PDF under 10 MB')
                    m.add_attachment(content,maintype='application',subtype='pdf',filename=f.name)
                build('gmail','v1',credentials=creds).users().messages().send(userId='me',body={'raw':base64.urlsafe_b64encode(m.as_bytes()).decode()}).execute(); History.objects.create(buyer=b,subject=p['subject'],status='Sent'); msg='Gmail accepted message; delivery not verified'
            elif action=='update':
                b=Buyer.objects.get(pk=p['buyer']); email=p.get('email','').strip().lower()
                if email and Buyer.objects.exclude(pk=b.pk).filter(email__iexact=email).exists(): raise ValueError('Duplicate email')
                b.email=email; b.validation='Missing'
                if email:
                    try: validate_email(email); b.validation='Format valid'
                    except ValidationError: b.validation='Invalid'
                b.save(); msg='Contact updated'
        except Exception as e: msg=f'Operation failed ({type(e).__name__}). Check credentials, input and connectivity.' if not isinstance(e,ValueError) else str(e)
    buyers=Buyer.objects.all().order_by('-id'); return render(request,'index.html',{'buyers':buyers,'history':History.objects.order_by('-created'),'msg':msg,'total':buyers.count(),'valid':buyers.filter(validation='Format valid').count(),'business':buyers.filter(classification='Business').count(),'sent':History.objects.filter(status='Sent').count(),'api':buyers.filter(source='Google Places API').count(),'countries':buyers.order_by().values('country').annotate(n=Count('id')).order_by('-n'),'sources':buyers.order_by().values('source').annotate(n=Count('id')).order_by('-n'),'validation_rows':buyers.order_by().values('validation').annotate(n=Count('id')).order_by('-n'),'manual':buyers.exclude(source='Google Places API').count()})
def export(request):
    response=HttpResponse(content_type='text/csv'); response['Content-Disposition']='attachment; filename=buyers.csv'; w=csv.writer(response); fields=FIELDS+['classification','validation']; w.writerow(fields)
    for b in Buyer.objects.all(): w.writerow([("'"+v if v.startswith(('=','+','-','@')) else v) for v in [str(getattr(b,k)) for k in fields]])
    return response
