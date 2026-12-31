import sqlite3,calendar,json,os,re,uuid,csv,io,copy,zipfile
from datetime import datetime,timedelta,timezone,date
from decimal import Decimal,InvalidOperation
from pathlib import Path
from xml.sax.saxutils import escape
VN=timezone(timedelta(hours=7))
def now(): return datetime.now(VN).replace(microsecond=0,tzinfo=None)
def today(): return now().date().isoformat()
def stamp(): return now().isoformat(' ')
def require(ok,msg):
    if not ok: raise ValueError(msg)
def usd(n): return f'\u0024{n/100:,.2f}'
def cents(x):
    try:
        a=Decimal(str(x).strip().replace('$','').replace(',','.'))*100
        require(a.is_finite() and 0<=a<=10**11 and a==int(a),'Số tiền USD không hợp lệ')
        return int(a)
    except (InvalidOperation,OverflowError): raise ValueError('Nhập tiền USD, ví dụ 4.99')
def when(x,zone=7,fmt='ISO'):
    x=x.strip()
    try:
        if fmt=='ISO': d=datetime.fromisoformat(x.replace('Z','+00:00'))
        else:
            day,_,clock=x.partition(' ')
            d=datetime.combine(datetime.strptime(day,'%d/%m/%Y' if fmt=='DMY' else '%m/%d/%Y').date(),datetime.fromisoformat('2000-01-01T'+(clock or '00:00')).timetz())
    except ValueError: raise ValueError('Ngày hoặc giờ không hợp lệ: '+x)
    if not d.tzinfo:d=d.replace(tzinfo=timezone(timedelta(hours=zone)))
    d=d.astimezone(VN).replace(tzinfo=None,microsecond=0)
    require(date(2000,1,1)<=d.date()<=now().date(),'Ngày ngoài phạm vi hoặc ở tương lai')
    return d.isoformat(' ')
def extend(start,m,days=0):
    d=date.fromisoformat(start)
    y,n=divmod(d.year*12+d.month-1+m,12)
    return (date(y,n+1,min(d.day,calendar.monthrange(y,n+1)[1]))+timedelta(days=days)).isoformat()
langs=['English','Português','Español']
kinds=['Chào mừng','Xác nhận thanh toán','Còn 3 ngày','Còn 1 ngày','Hết hạn','Gia hạn','Tặng VIP','Email nhận VIP']
templates=[
['Welcome to {channel}, {name}! Your access is valid until {end}.','We received your payment of {amount} for {channel}. Thank you!','Your {channel} access expires in 3 days, on {end}.','Your {channel} access expires tomorrow, {end}.','Your {channel} access expired on {end}.','Your {channel} membership has been renewed until {end}.','Enjoy complimentary access to {channel} until {end}!','Hi {name}, thanks for joining {channel}! Please message {contact} on Telegram with your Ko-fi payment reference to receive access. Please do not send card details.'],
['Boas-vindas ao {channel}, {name}! Seu acesso é válido até {end}.','Recebemos seu pagamento de {amount} para o {channel}. Agradecemos!','Seu acesso ao {channel} vence em 3 dias, em {end}.','Seu acesso ao {channel} vence amanhã, {end}.','Seu acesso ao {channel} venceu em {end}.','Sua assinatura do {channel} foi renovada até {end}.','Aproveite seu acesso gratuito ao {channel} até {end}!','Olá, {name}! Para receber seu acesso ao {channel}, envie o código de pagamento do Ko-fi para {contact} pelo Telegram. Não envie dados do cartão.'],
['¡Te damos la bienvenida a {channel}, {name}! Tu acceso vence el {end}.','Recibimos tu pago de {amount} para {channel}. ¡Gracias!','Tu acceso a {channel} vence en 3 días, el {end}.','Tu acceso a {channel} vence mañana, {end}.','Tu acceso a {channel} venció el {end}.','Renovamos tu acceso a {channel} hasta el {end}.','¡Disfruta tu acceso de regalo a {channel} hasta el {end}!','¡Hola, {name}! Para recibir tu acceso a {channel}, envía tu referencia de pago de Ko-fi a {contact} por Telegram. No envíes datos de tu tarjeta.']]
def initial():
    return dict(version=1,seq=0,people={},tx=[],log=[],done=[],contact='',plans=['VIP '+l for l in langs],prices=['2.99']*3,templates=copy.deepcopy(templates))
def upgrade(s):
    # Dữ liệu cũ chưa có giá gói 3 tháng; giá mẫu ban đầu đổi sang bảng giá 2 gói.
    if 'prices3' not in s:
        s['prices3']=['7.99']*3
        if s.get('prices')==['4.99','2.99','2.99']:s['prices']=['2.99']*3
    s.setdefault('bot',dict(chats=['','',''],seen={},links={},requests=[]))
    return s
def price(s,ch,m):
    return cents(s['prices3'][ch]) if m==3 else cents(s['prices'][ch])*m
def check(s):
    require(len(s.get('prices3',[0]*3))==3,'Thiếu cấu hình giá 3 tháng')
    if 'bot' in s:require(len(s['bot']['chats'])==3 and all(l['id'] in s['people'] and l['ch'] in range(3) for l in [*s['bot']['links'].values(),*s['bot']['requests']]),'Dữ liệu bot lỗi')
    require(s.get('version')==1 and initial().keys()<=s.keys(),'Không phải bản sao TRI V1')
    require(len(s['plans'])==len(s['prices'])==len(s['templates'])==3 and all(len(a)==8 for a in s['templates']),'Thiếu cấu hình')
    require(all(t['id'] in s['people'] and t['ch'] in range(3) and t['end'] for t in s['tx']),'Dữ liệu giao dịch lỗi')
    require(isinstance(s['seq'],int) and s['seq']>=0 and isinstance(s['log'],list) and isinstance(s['done'],list),'Sai cấu trúc bản sao')
    for key,p in s['people'].items():
        require(re.fullmatch(r'TRI-[0-9]+',key) and int(key[4:])<=s['seq'] and set('name email display user tid verified lang note country subs'.split())<=p.keys(),'Hồ sơ lỗi')
        for c,a in p['subs'].items():
            require(c in ('0','1','2') and set('end last joined ever since force'.split())<=a.keys(),'Gói lỗi')
            date.fromisoformat(a['end']);datetime.fromisoformat(a['since'])
    refs=set()
    for t in s['tx']:
        require(set('ref at amt refunds gift start source'.split())<=t.keys() and t['ref'].casefold() not in refs and str(t['ch']) in s['people'][t['id']]['subs'],'Giao dịch không hợp lệ')
        refs.add(t['ref'].casefold());datetime.fromisoformat(t['at'])
        require(0<=sum(a['amt'] for a in t['refunds'])<=t['amt'],'Lỗi hoàn tiền')
        for a in t['refunds']:datetime.fromisoformat(a['at'])
def person(s,p,key=None,unique=False):
    p={k:str(p.get(k,'')).strip() for k in ('name','email','country','tid','user','display','note','lang')}
    p['email']=p['email'].lower();p['user']=p['user'].lstrip('@')
    require(p['name'] or p['email'] or p['display'],'Thiếu tên hoặc email')
    require(not p['email'] or re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',p['email']),'Kiểm tra email')
    require(not p['tid'] or re.fullmatch('[1-9][0-9]{0,18}',p['tid']),'Telegram ID phải là số dương')
    require(not p['user'] or re.fullmatch('[A-Za-z0-9_]{1,32}',p['user']),'Username không hợp lệ')
    for i,q in ([] if unique else s['people'].items()):
        if key==i: continue
        for f in ('tid','email','user'):
            require(not p[f] or q[f].lower()!=p[f].lower(),f'{f} trùng với {i}. Kiểm tra trước khi liên kết.')
    if not key:
        s['seq']+=1;key=f"TRI-{s['seq']:03d}"
    old=s['people'].get(key,{})
    p['subs']=old.get('subs',{})
    p['verified']=old.get('verified',False) and all(p[f]==old[f] for f in ['tid','user','display','email'])
    s['people'][key]=p
    return key
def verify(p):
    require(p['tid'] or p['user'] or p['display'],'Nhập ID, username hoặc tên danh bạ trước')
    p['verified']=True
def span(t):
    # Giao dịch cũ chưa lưu kỳ hạn: suy ra từ ngày bắt đầu và kết thúc.
    if 'm' in t:return t['m'],t['days']
    for m in (1,3,6,12):
        if extend(t['start'],m)==t['end']:return m,0
    return 0,(date.fromisoformat(t['end'])-date.fromisoformat(t['start'])).days
def replay(txs):
    # Tính lại hạn của một kênh theo thứ tự ngày thu.
    end=since='';slots=[]
    for t in sorted(txs,key=lambda t:t['at']):
        if end<=t['at'][:10]:since=t['at']
        start=max(t['at'][:10],end);end=extend(start,*span(t));slots.append((t,start,end))
    return end,since,slots
def pay(s,key,ch,at,amt,ref,m=1,days=0,gift=False,source='Tay',unique=False):
    ref=ref.strip()
    require(gift or amt>0,'Khoản thu phải lớn hơn 0')
    require(gift or ref,'Nhập mã giao dịch Ko-fi để chống trùng')
    require(m in (0,1,3,6,12) and (m or (gift and 0<days<=3650)),'Kỳ hạn không hợp lệ')
    if gift:ref='GIFT-'+uuid.uuid4().hex[:12];amt=0
    for t in ([] if unique else s['tx']):
        require(t['ref'].casefold()!=ref.casefold(),'Mã đã dùng cho '+t['id'])
    p=s['people'][key];c=str(ch);old=p['subs'].get(c,{})
    if at<old.get('last',''):
        t=dict(id=key,ch=ch,ref=ref,at=at,start='',end='',amt=amt,gift=gift,refunds=[],source=source,m=m,days=days)
        chain=[x for x in s['tx'] if x['id']==key and x['ch']==ch]
        before=replay(chain)[0];end,since,slots=replay(chain+[t])
        if before==old['end']:
            t['start'],t['end']=next((a,b) for x,a,b in slots if x is t)
            old['end'],old['since']=end,since
        else:
            # Hạn từng bị cắt do hoàn tiền: không khôi phục các kỳ đã cắt, chỉ tính kỳ của khoản này.
            t['start']=at[:10];t['end']=extend(at[:10],m,days);old['end']=max(old['end'],t['end'])
        if old['end']>today():old['force']=False
        s['tx'].append(t);return
    start=max(at[:10],old.get('end',''))
    end=extend(start,m,days)
    p['subs'][c]=dict(end=end,last=at,joined=old.get('joined',False),ever=old.get('ever',False),since=old.get('since',at) if old.get('end','')>at[:10] else at,force=False,auto=old.get('auto',False))
    s['tx'].append(dict(id=key,ch=ch,ref=ref,at=at,start=start,end=end,amt=amt,gift=gift,refunds=[],source=source,m=m,days=days))
def contact(x):
    x=re.sub(r'^(https?://)?t\.me/','@',x.strip())
    if x.startswith('@'):return 'user',x[1:]
    return ('tid' if x.isdigit() else 'display'),x
def find(s,mail,tele):
    # Tìm khách cũ theo email hoặc Telegram; hai thông tin phải thuộc cùng một người.
    f,v=contact(tele);mail=mail.strip().lower()
    a=next((k for k,p in s['people'].items() if mail and p['email']==mail),None)
    b=next((k for k,p in s['people'].items() if f!='display' and v and p[f].lower()==v.lower()),None)
    require(not (a and b and a!=b),f'Email thuộc {a} nhưng Telegram thuộc {b}. Kiểm tra lại.')
    return a or b
def quick(s,nm,mail,tele,ch,m,amt,ref,joined=True,key=None,auto=None,at=None):
    f,v=contact(tele);require(mail.strip(),'Nhập email Ko-fi');require(v or not joined,'Nhập Telegram của khách, hoặc bỏ tick đã thêm vào kênh')
    old=find(s,mail,tele);require(not key or old in (None,key),f'Thông tin này thuộc khách {old}. Kiểm tra lại.');key=key or old
    p=dict(s['people'][key]) if key else dict(lang=langs[ch])
    for k,x in [('email',mail.strip().lower())]+([(f,v)] if v else []):
        require(not p.get(k) or p[k].lower()==x.lower(),f'{key} đang có thông tin khác: {p.get(k)}. Mở hồ sơ để kiểm tra trước.')
        p[k]=p.get(k) or x
    p['name']=p.get('name') or nm
    key=person(s,p,key)
    if v:verify(s['people'][key])
    pay(s,key,ch,at or stamp(),amt,ref,m);a=s['people'][key]['subs'][str(ch)]
    if joined:a['joined']=a['ever']=True
    if auto is not None:a['auto']=auto
    return key
def linkof(s,key,ch):
    return next((u for u,l in s['bot']['links'].items() if l['id']==key and l['ch']==ch),'')
def asking(s,key,ch):
    return [r for r in s['bot']['requests'] if r['id']==key and r['ch']==ch]
def ingest(s,updates):
    # Ghi nhận tin từ Telegram. Trả về True nếu dữ liệu thay đổi.
    b=s['bot'];before=json.dumps(b,sort_keys=True)
    for u in updates:
        if 'chat_join_request' in u:
            q=u['chat_join_request'];l=b['links'].get((q.get('invite_link') or {}).get('invite_link'));who=q['from']
            if not l or b['chats'][l['ch']]!=str(q['chat']['id']):continue
            nm=' '.join(x for x in (who.get('first_name',''),who.get('last_name','')) if x)
            b['requests']=[r for r in b['requests'] if not (r['uid']==str(who['id']) and r['ch']==l['ch'])]
            b['requests'].append(dict(id=l['id'],ch=l['ch'],uid=str(who['id']),name=nm,user=who.get('username',''),at=stamp()))
        elif 'my_chat_member' in u:
            q=u['my_chat_member'];chat=q['chat']
            if chat['type'] in ('channel','supergroup'):
                if q['new_chat_member']['status']=='administrator':b['seen'][str(chat['id'])]=chat.get('title','')
                else:b['seen'].pop(str(chat['id']),None)
        elif 'channel_post' in u:
            chat=u['channel_post']['chat'];b['seen'][str(chat['id'])]=chat.get('title','')
    return json.dumps(b,sort_keys=True)!=before
def admit(s,r):
    # Đúng khách đã được duyệt: lưu Telegram vào hồ sơ, đánh dấu đã vào kênh, bỏ link.
    key,ch=r['id'],r['ch'];a=s['people'][key]['subs'].get(str(ch))
    require(a and a['end']>today(),'Gói của khách không còn hạn. Hãy gia hạn trước.')
    person(s,dict(s['people'][key],tid=r['uid'],user=r['user'],display=r['name']),key);verify(s['people'][key])
    a=s['people'][key]['subs'][str(ch)];a['joined']=a['ever']=True;b=s['bot']
    b['requests']=[x for x in b['requests'] if not (x['id']==key and x['ch']==ch)]
    b['links']={u:l for u,l in b['links'].items() if not (l['id']==key and l['ch']==ch)}
def refund(s,t,n,remove=False):
    left=t['amt']-sum(a['amt'] for a in t['refunds'])
    require(0<n<=left,'Số hoàn vượt số dư giao dịch hoặc bằng 0')
    t['refunds'].append(dict(at=stamp(),amt=n))
    if n==left and remove:
        a=s['people'][t['id']]['subs'][str(t['ch'])]
        a['end']=min(today(),a['end']);a['force']=a['joined'];a['auto']=False
def tasks(s):
    for key,p in s['people'].items():
        for c,a in p['subs'].items():
            n=(date.fromisoformat(a['end'])-now().date()).days
            h=max(0,int((now()-datetime.fromisoformat(a['since'])).total_seconds()/3600))
            typ=''
            if n<=0:
                if a.get('auto'):typ='Kiểm tra Ko-fi'
                elif a['joined']:typ='Loại sau hoàn tiền' if a['force'] else 'Cần loại khỏi kênh'
            elif not p['verified']:typ='Chờ liên kết'
            elif not a['joined']:typ='Cần thêm lại' if a['ever'] else 'Chờ thêm vào kênh'
            elif n<=3 and not a.get('auto'):typ='Nhắc 1 ngày' if n==1 else 'Nhắc 3 ngày'
            token='|'.join([key,c,a['end'],typ])
            if typ and token not in s['done']:yield key,int(c),typ,h,n,token
def complete(s,row):
    key,ch,typ,h,n,token=row
    require(any(t[-1]==token for t in tasks(s)),'Việc đã thay đổi, hãy tải lại')
    p=s['people'][key];a=p['subs'][str(ch)]
    require(typ!='Kiểm tra Ko-fi','Kiểm tra Ko-fi rồi gia hạn hoặc bỏ dấu hàng tháng')
    if typ=='Chờ liên kết':verify(p)
    elif 'loại' in typ.lower():a['joined']=False;a['force']=False
    elif 'thêm' in typ:a['ever']=a['joined']=True
    else:s['done'].append(token)
def loadcsv(path,enc,sep):
    raw=Path(path).read_text(encoding=enc)
    if not sep:sep=csv.Sniffer().sniff(raw[:8192],delimiters=',;\t').delimiter
    rows=[a for a in csv.reader(io.StringIO(raw),delimiter=sep) if any(i.strip() for i in a)]
    require(rows and len(rows[0])>1,'Không đọc được cột. Thử dấu phân cách khác.')
    require(all(len(a)==len(rows[0]) for a in rows),'Có dòng thiếu/thừa cột. Kiểm tra file.')
    return rows
def preview(base,rows,cols,ch,m,zone,fmt,status):
    s=copy.deepcopy(base);out=[];valid=[]
    for pos,row in enumerate(rows[1:],2):
        val=lambda k:row[cols[k]].strip() if cols.get(k,-1)>=0 else ''
        ref=val('ref');mail=val('email').lower()
        entry=[pos,ref,mail,val('at'),val('amt'),'']
        out.append(entry)
        try:
            require(ref and mail,'Thiếu mã hoặc email')
            require(cols.get('currency',-1)<0 or val('currency').upper()=='USD','Không phải USD')
            if cols.get('status',-1)>=0:require(status and val('status').casefold()==status.casefold(),'Trạng thái chưa khớp')
            if cols.get('tier',-1)>=0:require(val('tier').casefold()==s['plans'][ch].casefold(),'Gói không khớp kênh')
            at=when(val('at'),zone,fmt);entry[3]=at
            amt=cents(val('amt'));require(amt>0,'Không phải khoản thu')
            valid.append((at,pos,mail,ref,amt,val('name'),entry))
        except Exception as e:entry[-1]='Bỏ qua · '+str(e)
    refs={t['ref'].casefold():t for t in s['tx']}
    mails={p['email']:i for i,p in s['people'].items()}
    for at,pos,mail,ref,amt,name,entry in sorted(valid):
        try:
            old=refs.get(ref.casefold())
            require(not old,'Trùng mã '+(old['id'] if old else ''))
            key=mails.get(mail)
            how='Khách mới' if not key else ('Gia hạn' if str(ch) in s['people'][key]['subs'] else 'Thêm kênh')
            if not key:key=person(s,dict(email=mail,name=name,lang=langs[ch]),unique=True)
            late=at<s['people'][key]['subs'].get(str(ch),{}).get('last','')
            pay(s,key,ch,at,amt,ref,m,source='CSV',unique=True)
            if late:how='Bổ sung ngày cũ · hạn '+s['people'][key]['subs'][str(ch)]['end']
            refs[ref.casefold()]=s['tx'][-1];mails[mail]=key
            entry[-1]=how+' · '+key
        except Exception as e:entry[-1]='Bỏ qua · '+str(e)
    return s,out
class Store:
    def __init__(self,root):
        self.root=Path(root);self.root.mkdir(exist_ok=True,parents=True)
        self.db=sqlite3.connect(self.root/'tri.sqlite')
        self.db.execute('CREATE TABLE IF NOT EXISTS tri (id INTEGER PRIMARY KEY, data TEXT)')
        self.db.execute('INSERT OR IGNORE INTO tri VALUES(1,?)',(json.dumps(upgrade(initial())),));self.db.commit()
        self.s=self.read();check(self.s)
        self.backdir=Path((self.root/'backup.txt').read_text('utf8')) if (self.root/'backup.txt').exists() else self.root/'Sao luu'
    def read(self,id=1):
        row=self.db.execute('SELECT data FROM tri WHERE id=?',(id,)).fetchone()
        require(row,'Không còn đợt nhập có thể hoàn tác')
        return upgrade(json.loads(row[0]))
    def backup(self,reason='tay'):
        self.backdir.mkdir(parents=True,exist_ok=True)
        path=self.backdir/('TRI-'+(today() if reason=='ngay' else now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:5])+'-'+reason+'.json')
        if reason!='ngay' or not path.exists():
            tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(self.s,ensure_ascii=False),'utf8');os.replace(tmp,path)
        return path
    def save(self,s,label,imp=False):
        check(s)
        if imp:self.backup('truoc-nhap')
        s['log'].append([stamp(),label])
        with self.db:
            self.db.execute('DELETE FROM tri WHERE id=2')
            if imp:self.db.execute('INSERT INTO tri SELECT 2,data FROM tri WHERE id=1')
            self.db.execute('UPDATE tri SET data=? WHERE id=1',(json.dumps(s,ensure_ascii=False),))
        self.s=s
    def undo(self):
        s=self.read(2);s['seq']=self.s['seq'];s['log']=self.s['log'][:];self.save(s,'Hoàn tác nhập CSV')
    def restore(self,path):
        s=upgrade(json.loads(Path(path).read_text('utf8')));check(s);self.backup('truoc-khoi-phuc')
        s['seq']=max(s['seq'],self.s['seq']);self.save(s,'Khôi phục '+Path(path).name)

