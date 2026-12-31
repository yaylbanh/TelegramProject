# Chạy bot với máy chủ Telegram giả lập trên máy, không gọi Telegram thật.
import json,sys,tempfile,threading,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
sys.stdout.reconfigure(encoding='utf8')
from manager import *
TOKEN='123456:'+'x'*35;CH=['-1001','-1002','-1003'];calls=[];queue=[];acked=[0];status={};fail={};links=[0]
class Fake(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_POST(self):
        a=json.loads(self.rfile.read(int(self.headers['Content-Length'])));_,tok,m=self.path.split('/');code=200
        if tok!='bot'+TOKEN:out=dict(ok=False,description='Unauthorized');code=401
        elif m in fail:out=dict(ok=False,description=fail[m]);code=400
        else:
            if m!='getUpdates':calls.append((m,a))
            r=True
            if m=='getMe':r=dict(id=9,username='tri_test_bot')
            elif m=='getUpdates':
                acked[0]=max(acked[0],a['offset']);t=time.time()
                while time.time()-t<.4 and not [u for u in queue if u['update_id']>=a['offset']]:time.sleep(.02)
                r=[u for u in queue if u['update_id']>=a['offset']]
            elif m=='createChatInviteLink':links[0]+=1;r=dict(invite_link=f'https://t.me/+fake{links[0]}')
            elif m=='getChatMember':r=dict(status='administrator',can_invite_users=True,can_restrict_members=True) if a['user_id']==9 else dict(status=status.get(a['user_id'],'member'))
            out=dict(ok=True,result=r)
        b=json.dumps(out).encode();self.send_response(code);self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
srv=ThreadingHTTPServer(('127.0.0.1',0),Fake);threading.Thread(target=srv.serve_forever,daemon=True).start();tgbot.BASE=f'http://127.0.0.1:{srv.server_port}'
app=QApplication([]);app.setStyle('Fusion');app.setStyleSheet(style);ex=[]
def err(*a):traceback.print_exception(*a);ex.append(a)
sys.excepthook=err;shots=sys.argv[1] if len(sys.argv)>1 else ''
def wait(cond,what,secs=8):
    t=time.time()
    while not cond():
        app.processEvents();time.sleep(.01);assert time.time()-t<secs,'quá lâu: '+what
def click(d,t):[b for b in d.findChildren(QPushButton) if b.text()==t][0].click()
def script(*steps):
    # Lần lượt trả lời từng hộp thoại hiện ra.
    todo=list(steps);t=QTimer(app);busy=[0]
    def go():
        d=app.activeModalWidget()
        if d and todo and d is not busy[0]:
            busy[0]=d;s=todo.pop(0)
            if not todo:t.stop()
            QTimer.singleShot(0,lambda:s(d) if callable(s) else click(d,s))
    t.timeout.connect(go);t.start(30);return todo
ok=lambda d:d.accept()
def join(uid,first,user,link,chat=CH[0]):
    who=dict(id=uid,first_name=first);who.update(dict(username=user) if user else {})
    queue.append(dict(update_id=len(queue)+1,chat_join_request={'chat':dict(id=int(chat)),'from':who,'invite_link':dict(invite_link=link)}))
def sel(k):w.grid.selectRow(next(i for i,x in enumerate(w.keys) if x[0]==k))
def label(k):return next(w.grid.item(i,0).text() for i,x in enumerate(w.keys) if x[0]==k)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    try:tgbot.api('1:bad','getMe');raise AssertionError
    except tgbot.BotError as e:assert e.code==401 and 'bad' not in str(e)
    tgbot.savetoken(tmp,TOKEN);assert TOKEN.encode() not in Path(tmp,'bot.dat').read_bytes() and tgbot.loadtoken(tmp)==TOKEN
    db=Store(tmp);w=Main(db);w.setAttribute(Qt.WA_DontShowOnScreen);w.show();w.startbot(TOKEN)
    # Bot tự nhận ra kênh khi được thêm làm quản trị viên
    for i,c in enumerate(CH):queue.append(dict(update_id=len(queue)+1,my_chat_member=dict(chat=dict(id=int(c),type='channel',title=['VIP EN','VIP PT','VIP ES'][i]),new_chat_member=dict(status='administrator'))))
    w.showpage(7);wait(lambda:len(db.s['bot']['seen'])==3 and acked[0]==4,'nhận kênh')
    for i,b in enumerate(w.findChildren(QComboBox)[-3:]):b.setCurrentIndex(i+1)
    app.processEvents()
    if shots:w.grab().save(shots+'/bot.png')
    script(ok);click(w,'Lưu kênh');assert db.s['bot']['chats']==CH;w.showpage(0)
    # Khách mới, không cần Telegram: tạo link riêng
    def fillin(d):
        e=d.findChildren(QLineEdit);e[0].setText('a@example.org');e[1].setText('Demo A');e[-1].setText('P1')
        assert not d.findChildren(QCheckBox)[0].isChecked();click(d,'Lưu')
    def linkbox(d):
        text=d.findChildren(QPlainTextEdit)[0].toPlainText();assert 'https://t.me/+fake1' in text
        if shots:d.grab().save(shots+'/link.png')
        d.reject()
    left=script(fillin,ok,linkbox);w.quick();assert not left and not ex
    assert calls[-1]==('createChatInviteLink',dict(chat_id=CH[0],name='TRI-001',creates_join_request=True)) and label('TRI-001')=='Chờ khách bấm link'
    # Hai người bấm cùng link, một link lạ bị bỏ qua; đang mở hộp thoại thì chưa ghi
    seen=[]
    def hold(d):
        n=acked[0];join(501,'Demo A','demo_a','https://t.me/+fake1');join(502,'Stranger','','https://t.me/+fake1');join(503,'Other','','https://t.me/+other')
        t=time.time()
        while time.time()-t<1.2:app.processEvents();time.sleep(.01)
        seen.append((len(db.s['bot']['requests']),acked[0]==n));d.reject()
    script(hold);w.quick();assert seen==[(0,True)]
    wait(lambda:len(db.s['bot']['requests'])==2 and acked[0]==len(queue)+1,'yêu cầu vào kênh');assert label('TRI-001')=='Duyệt vào kênh'
    # Telegram báo lỗi thì không được đánh dấu đã vào
    sel('TRI-001');fail['approveChatJoinRequest']='Bad Request: not enough rights';n=len(ex);script(lambda d:click(d,'Duyệt'))
    try:click(w,'Xong việc này')
    except ValueError:pass
    wait(lambda:len(ex)>n,'báo lỗi quyền');ex.clear();fail.clear();assert not db.s['people']['TRI-001']['subs']['0']['joined']
    def approve(d):
        if shots:d.grab().save(shots+'/review.png')
        click(d,'Duyệt')
    sel('TRI-001');left=script(approve,ok);click(w,'Xong việc này');p=db.s['people']['TRI-001'];assert not left
    assert p['tid']=='501' and p['user']=='demo_a' and p['verified'] and p['subs']['0']['joined'] and not db.s['bot']['links'] and not db.s['bot']['requests']
    assert [(m,a.get('user_id')) for m,a in calls[-3:]]==[('approveChatJoinRequest',501),('declineChatJoinRequest',502),('revokeChatInviteLink',None)]
    # Hết hạn: hỏi trước, bấm Không thì không loại; bấm Có thì loại theo ID rồi gỡ chặn
    s=copy.deepcopy(db.s);s['people']['TRI-001']['subs']['0']['end']=today();db.save(s,'test');w.refresh();assert label('TRI-001')=='Loại khỏi kênh'
    n=len(calls);sel('TRI-001');script('Không');click(w,'Xong việc này');assert len(calls)==n
    status[501]='administrator';sel('TRI-001');script('Có')
    try:click(w,'Xong việc này')
    except ValueError:pass
    wait(lambda:ex,'chặn loại quản trị viên');ex.clear();assert calls[-1][0]=='getChatMember' and db.s['people']['TRI-001']['subs']['0']['joined']
    status.clear();sel('TRI-001');script('Có');click(w,'Xong việc này')
    assert [(m,a['user_id']) for m,a in calls[-3:]]==[('getChatMember',501),('banChatMember',501),('unbanChatMember',501)] and not db.s['people']['TRI-001']['subs']['0']['joined']
    # Bản sao lưu không chứa token, dữ liệu cũ không có phần bot vẫn mở được
    assert TOKEN not in db.backup().read_text('utf8');old=initial();check(old);assert upgrade(old)['bot']['chats']==['','','']
    w.showpage(0);app.processEvents();w.stopbot();assert not ex;w.close();db.db.close()
srv.shutdown();print('OK')
