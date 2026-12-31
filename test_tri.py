import os,tempfile,sys
sys.stdout.reconfigure(encoding='utf8')
from manager import *
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(style)
ex=[]
def err(*a):
    traceback.print_exception(*a);ex.append(a)
sys.excepthook=err
with tempfile.TemporaryDirectory() as tmp:
    db=Store(tmp);w=Main(db);w.setAttribute(Qt.WA_DontShowOnScreen);w.show();app.processEvents();w.tick()
    assert extend('2024-01-31',1)=='2024-02-29'
    assert when('2025-01-31 19:00:00',0)=='2025-02-01 02:00:00'
    rows=[['id','email','time','amount'],['001','a@example.org',stamp(),'4.99'],['001','b@example.org',stamp(),'2.99'],['','',stamp(),'1']]
    cols=dict(ref=0,email=1,at=2,amt=3)
    s,out=preview(db.s,rows,cols,0,1,7,'ISO','');print(out);assert len(s['people'])==1
    db.save(s,'CSV',True);db.undo();assert not db.s['people']
    s,out=preview(db.s,rows,cols,0,1,7,'ISO','');k=list(s['people'])[0];p=s['people'][k]
    assert len(list(tasks(s)))==1
    p['user']='test';verify(p);complete(s,next(tasks(s)));assert not list(tasks(s))
    pay(s,k,1,stamp(),0,'',0,3,True);complete(s,next(tasks(s)))
    assert list(tasks(s))[0][2]=='Nhắc 3 ngày';complete(s,next(tasks(s)))
    pay(s,k,2,stamp(),299,'MX1')
    assert len(p['subs'])==3
    refund(s,s['tx'][0],100);assert balance(s['tx'][0])==399
    refund(s,s['tx'][0],399,True);assert p['subs']['1']['end']>today()
    assert list(tasks(s))[0][2]=='Loại sau hoàn tiền'
    db.save(s,'test');b=db.backup();db.restore(b)
    export(db.s,str(Path(tmp)/'test.xlsx'));assert not zipfile.ZipFile(Path(tmp)/'test.xlsx').testzip()
    k0=k
    def fresh():
        s=initial();return s,person(s,dict(name='A',email='a@example.org'))
    ago=lambda n:(now()-timedelta(days=n)).isoformat(' ')
    # Nhập muộn phải ra cùng hạn như nhập đúng thứ tự, kể cả giao dịch cũ chưa lưu kỳ hạn
    for old,new in [(1,0),(20,0),(200,0),(40,35)]:
        for legacy in (False,True):
            for gift in (False,True):
                def newer(s,k):pay(s,k,0,ago(new),0 if gift else 499,'NEW',0 if gift else 1,3 if gift else 0,gift)
                s,k=fresh();pay(s,k,0,ago(old),499,'OLD');newer(s,k);want=s['people'][k]['subs']['0']
                s,k=fresh();newer(s,k)
                if legacy:
                    for t in s['tx']:del t['m'],t['days']
                pay(s,k,0,ago(old),499,'OLD');check(s);assert s['people'][k]['subs']['0']==want,(old,new,legacy,gift)
    s,k=fresh();pay(s,k,0,ago(0),0,'',0,3,True)
    s,out=preview(s,[['id','email','time','amount'],['K1','a@example.org',ago(1),'4.99']],cols,0,1,7,'ISO','')
    assert len(s['tx'])==2 and out[0][-1].startswith('Bổ sung'),out
    s,k=fresh();pay(s,k,0,ago(0),499,'A1',12);refund(s,s['tx'][0],499,True);pay(s,k,0,ago(5),499,'A0')
    assert s['people'][k]['subs']['0']['end']==extend(ago(5)[:10],1)
    s=initial();s['prices']=['4.99','2.99','2.99'];upgrade(s);assert [price(s,0,m) for m in (1,3,6)]==[299,799,1794]
    s['prices'][0]='4.99';upgrade(s);assert price(s,0,1)==499
    k=quick(s,'Ana','Ana@example.org','https://t.me/ana_vip',1,3,799,'Q1');a=s['people'][k]['subs']['1']
    assert a['end']==extend(today(),3) and a['joined'] and s['people'][k]['user']=='ana_vip' and not list(tasks(s))
    assert quick(s,'','ana@example.org','@ana_vip',1,1,299,'Q2')==k and a is not s['people'][k]['subs']['1'] and s['people'][k]['subs']['1']['end']==extend(extend(today(),3),1)
    k2=quick(s,'Bo','bo@example.org','Bo Silva',0,1,299,'Q3',False);assert k2!=k and list(tasks(s))[0][2]=='Chờ thêm vào kênh'
    for bad in [('ana@example.org','@other','Q4'),('new@example.org','@ana_vip','Q4'),('c@example.org','@cc','Q1'),('','@dd','Q4'),('e@example.org','','Q4')]:
        try:quick(copy.deepcopy(s),'',bad[0],bad[1],0,1,299,bad[2])
        except ValueError:pass
        else:raise AssertionError(bad)
    n=len(s['people']);quick(s,'','bo@example.org','Bo Silva',0,1,299,'Q5',True,k2);assert len(s['people'])==n
    try:quick(copy.deepcopy(s),'','ana@example.org','Bo Silva',0,1,299,'Q6',True,k2);raise AssertionError
    except ValueError:pass
    # Khách hàng tháng: không nhắc trước hạn, tới kỳ chỉ báo kiểm tra Ko-fi
    s=initial();back=lambda n:(now()-timedelta(days=n)).isoformat(' ');types=lambda:[t[2] for t in tasks(s)]
    k=quick(s,'E','e@example.org','@eb_vip',0,1,500,'M1',True,None,True,back(29));a=s['people'][k]['subs']['0'];a['end']=extend(today(),0,2);assert types()==[]
    a['auto']=False;assert types()==['Nhắc 3 ngày'];a['auto']=True;a['end']=today();assert types()==['Kiểm tra Ko-fi']
    try:complete(s,next(tasks(s)));raise AssertionError
    except ValueError:pass
    a['auto']=False;assert types()==['Cần loại khỏi kênh'];a['auto']=True
    pay(s,k,0,stamp(),500,'M2');assert s['people'][k]['subs']['0']['auto'] and types()==[]
    refund(s,s['tx'][-1],500,True);assert not s['people'][k]['subs']['0']['auto'] and types()==['Loại sau hoàn tiền']
    check(s);old=initial();assert 'prices3' not in old;check(old)
    k=k0
    for i in range(7):
        w.showpage(i);app.processEvents();print('Page',i,w.minimumSizeHint().width(),w.minimumSizeHint().height())
    for call in [w.quick,lambda:w.edit(k),lambda:w.profile(k),lambda:w.payment(k,1),lambda:w.message(k,1),lambda:w.mapping(rows)]:
        QTimer.singleShot(100,lambda:app.activeModalWidget().reject());call()
    w.showpage(0);app.processEvents();w.grab().scaledToWidth(920).save('.build/test.png')
    assert not ex;w.close();db.db.close()
print('OK')

