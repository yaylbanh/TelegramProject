from core import *
import sys,traceback
import bot as tgbot
from PySide6.QtCore import Qt,QTimer,QLockFile,QUrl
from PySide6.QtGui import QDesktopServices,QFont,QColor,QIcon
from PySide6.QtWidgets import *
sys.path.insert(0,str(Path(__file__).parent/'.build/vendor'))
style="""
QWidget{background:#0d151f;color:#edf3fb;font:10.5pt 'Segoe UI'}
QLabel{background:transparent}
QLabel#title{font:700 21pt 'Segoe UI'}
QLabel#brand{font:800 18pt 'Segoe UI';color:#54e0c1}
QLabel#sub{color:#a3b7ca}
QFrame#panel,QWidget#side{background:#142130;border-radius:12px}
QPushButton{background:#233448;border-radius:7px;padding:9px 13px;font-weight:600}
QPushButton:hover{background:#34506b}
QPushButton#nav{text-align:left;background:transparent;padding:13px;color:#b6c7dc}
QPushButton#nav:hover,QPushButton#nav:checked{background:#1c4146;color:#73e7cf}
QPushButton#primary{background:#57dec3;color:#082526}
QPushButton#primary:hover{background:#92f2dc}
QPushButton#danger{color:#ff9a9a;background:#462735}
QLineEdit,QComboBox,QPlainTextEdit,QSpinBox{background:#19293a;border:1px solid #324459;border-radius:6px;padding:7px;selection-background-color:#216b72}
QTableWidget{background:#111d2b;alternate-background-color:#142130;border:1px solid #223449;border-radius:7px;selection-background-color:#245057;selection-color:white}
QHeaderView::section{background:#1d3044;color:#bed2e3;padding:10px;border:0;font-weight:600}
QTableWidget::item{padding:5px} QTableWidget::item:selected{background:#23515c;color:#ffffff}
QScrollBar{background:#162435}
QScrollBar::handle{background:#415971;border-radius:5px;min-height:22px}
QDialog{background:#0d151f}
QMenu{background:#19293a;border:1px solid #324459;padding:6px} QMenu::item{padding:9px 26px} QMenu::item:selected{background:#23515c}
"""
def lab(t,obj=''):
    a=QLabel(str(t));a.setTextFormat(Qt.PlainText);a.setObjectName(obj);a.setWordWrap(obj=="sub" and len(str(t))>36);return a
def btn(t,fn,obj=''):
    a=QPushButton(t);a.setCursor(Qt.PointingHandCursor);a.setObjectName(obj);a.setAutoDefault(False);a.clicked.connect(lambda:fn());return a
def combo(items,i=0):
    a=QComboBox();a.addItems(items);a.setCurrentIndex(i);return a
def row(*items):
    h=QHBoxLayout()
    for a in items:
        if a is None:h.addStretch()
        else:h.addWidget(a)
    return h
def clear(l):
    while l.count():
        i=l.takeAt(0)
        if i.widget():i.widget().hide();i.widget().deleteLater()
        elif i.layout():clear(i.layout())
def ask(t):
    return confirmbox(t)
def confirmbox(t):
    b=QMessageBox(QApplication.activeWindow());b.setWindowTitle('TRI VIP Manager');b.setTextFormat(Qt.PlainText);b.setText(t)
    yes=b.addButton('Có',QMessageBox.YesRole);no=b.addButton('Không',QMessageBox.NoRole);b.setDefaultButton(no);b.exec()
    return b.clickedButton()==yes
def info(t):QMessageBox.information(QApplication.activeWindow(),'TRI VIP Manager',str(t))
def clip(t):
    require(t,'Chưa có nội dung');QApplication.clipboard().setText(t)
    QToolTip.showText(QApplication.activeWindow().mapToGlobal(QApplication.activeWindow().rect().center()),'Đã sao chép')
def dialog(title,width=550):
    d=QDialog(QApplication.activeWindow());d.setWindowTitle(title);d.setMinimumWidth(width)
    l=QVBoxLayout(d);l.setSpacing(12);l.setContentsMargins(22,20,22,20);l.addWidget(lab(title,'brand'))
    return d,l
def form(l):
    f=QFormLayout();f.setSpacing(8);l.addLayout(f);return f
def table():
    t=QTableWidget();t.setEditTriggers(QAbstractItemView.NoEditTriggers);t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection);t.setAlternatingRowColors(True);t.verticalHeader().hide();t.verticalHeader().setDefaultSectionSize(42)
    t.setShowGrid(False);t.horizontalHeader().setStretchLastSection(True);t.setMinimumHeight(125);return t
def fill(t,headers,rows):
    t.setUpdatesEnabled(False);t.clear();t.setColumnCount(len(headers));t.setHorizontalHeaderLabels(headers);t.setRowCount(len(rows))
    for i,vals in enumerate(rows):
        for j,v in enumerate(vals):
            a=QTableWidgetItem(str(v));a.setToolTip(str(v))
            for term,color in [('Duyệt vào','#5ce1bb'),('Gửi link','#f5c679'),('Kiểm tra Ko-fi','#7fc4ff'),('Hàng tháng','#7fc4ff'),('Loại khỏi','#ff9494'),('Thêm vào kênh','#f5c679'),('Thêm lại','#f5c679'),('Cần xác minh','#f5c679'),('Cần loại','#ff9494'),('Loại sau','#ff9494'),('Đã hết','#ff9494'),('Còn hạn','#5ce1bb'),('Chờ','#f5c679'),('Nhắc','#ffa76d'),('Bỏ qua','#ff9696'),('Sắp hết','#f3cd73'),('Đã vào','#61deca'),('Khẩn','#ff9797')]:
                if str(v).startswith(term):a.setForeground(QColor(color));break
            t.setItem(i,j,a)
    t.resizeColumnsToContents()
    for j in range(len(headers)):t.setColumnWidth(j,min(320,max(95,t.columnWidth(j)+12)))
    t.setUpdatesEnabled(True)
    if rows:t.selectRow(0)
def selected(t,values):
    i=t.currentRow();require(0<=i<len(values),'Chọn một dòng trước');return values[i]
def name(p):return p['name'] or p['display'] or p['email']
def tg(p):return '@'+p['user'] if p['user'] else p['tid'] or p['display'] or 'Chưa có'
def balance(t):return t['amt']-sum(a['amt'] for a in t['refunds'])
def state(a):
    n=(date.fromisoformat(a['end'])-now().date()).days
    return 'Đã hết hạn' if n<=0 else ('Sắp hết hạn' if n<=3 else 'Còn hạn')+f' · {n} ngày'
def records(s):
    for t in reversed(s['tx']):
        p=s['people'][t['id']]
        yield [t['at'],t['id'],name(p),s['plans'][t['ch']],t['ref'],usd(t['amt']),usd(t['amt']-balance(t)),usd(balance(t)),t['source'] if not t['gift'] else 'Quà tặng']
txhead=['Ngày thu · VN','Mã khách','Tên','Kênh','Mã giao dịch','Thu','Hoàn','Còn lại','Nguồn']
def export(s,path):
    import xlsxwriter
    with xlsxwriter.Workbook(path,{'strings_to_formulas':False,'strings_to_urls':False}) as b:
        head=b.add_format({'bg_color':'#12465A','font_color':'white','bold':True})
        money=b.add_format({'num_format':'"$"#,##0.00'})
        def sheet(title,headers,rows):
            sh=b.add_worksheet(title);sh.freeze_panes(1,2);sh.write_row(0,0,headers,head);sh.set_row(0,26)
            sh.set_column(0,len(headers)-1,24);sh.autofilter(0,0,len(rows),len(headers)-1)
            for i,vals in enumerate(rows,1):
                for j,v in enumerate(vals):sh.write(i,j,v,money if isinstance(v,float) else None)
        members=[];tx=[];refunds=[]
        for k,p in s['people'].items():
            for c,a in (p['subs'] or {'':{}}).items():
                members.append([k,name(p),p['email'],p['tid'],p['user'],p['display'],p['country'],p['lang'],s['plans'][int(c)] if c else '',a.get('end',''),state(a) if a else '', 'Đã vào' if a.get('joined') else 'Chưa vào',p['note']])
        for t,r in zip(reversed(s['tx']),records(s)):
            r[5:8]=[t['amt']/100,(t['amt']-balance(t))/100,balance(t)/100];tx.append(r+[t['start'],t['end']])
            for a in t['refunds']:refunds.append([a['at'],t['id'],t['ref'],a['amt']/100])
        sheet('Thành viên',['Mã','Tên','Email','Telegram ID','Username','Danh bạ','Quốc gia','Ngôn ngữ','Kênh','Hết hạn','Trạng thái','Telegram','Ghi chú'],members)
        sheet('Giao dịch',txhead+['Bắt đầu','Hạn ban đầu'],tx)
        sheet('Hoàn tiền',['Ngày hoàn','Mã khách','Mã giao dịch','USD'],refunds)
short={'Kiểm tra Ko-fi':'Kiểm tra Ko-fi','Chờ liên kết':'Cần xác minh','Chờ thêm vào kênh':'Thêm vào kênh','Cần thêm lại':'Thêm lại vào kênh','Nhắc 3 ngày':'Nhắc gia hạn','Nhắc 1 ngày':'Nhắc gia hạn','Cần loại khỏi kênh':'Loại khỏi kênh','Loại sau hoàn tiền':'Loại khỏi kênh'}
pages=['Màn hình chính','Khách hàng','Nhập Ko-fi','Giao dịch','Doanh thu','Mẫu tin nhắn','Cài đặt','Bot Telegram']
invite=['Hi {name}! Here is your private VIP link for {channel}:\n{link}\nOpen it and tap Request to Join. The link is only for you, please do not share it. I will approve you as soon as I see your request.','Olá, {name}! Aqui está o seu link VIP exclusivo do {channel}:\n{link}\nAbra e toque em Solicitar entrada. O link é só seu, por favor não compartilhe. Vou aprovar assim que receber seu pedido.','¡Hola, {name}! Este es tu enlace VIP privado de {channel}:\n{link}\nÁbrelo y toca Solicitar unirse. El enlace es solo para ti, por favor no lo compartas. Te aprobaré en cuanto vea tu solicitud.']
entering=('Chờ liên kết','Chờ thêm vào kênh','Cần thêm lại')
class Main(QWidget):
    def __init__(self,store):
        super().__init__();self.store=store;self.token='';self.worker=None;self.botstate='chưa cài';self.inbox=[];self.setWindowTitle('TRI VIP Manager   |   Truong Reino Imortal');self.resize(1080,700)
        h=QHBoxLayout(self);h.setContentsMargins(12,12,12,12)
        self.body=QVBoxLayout();self.body.setContentsMargins(18,12,14,9);self.body.setSpacing(15);h.addLayout(self.body,1)
        self.showpage(0);self.timer=QTimer(self);self.timer.timeout.connect(self.tick);self.timer.start(60000);self.last='';self.drainer=QTimer(self);self.drainer.timeout.connect(self.drain)
    @property
    def s(self):return self.store.s
    def tick(self):
        if self.last!=today():
            self.last=today();self.store.backup('ngay')
        if self.index in [0,1,4] and not QApplication.activeModalWidget():self.refresh(True)
    def startbot(self,token):
        self.stopbot();self.token=token
        if not token:return
        self.botstate='đang kết nối';self.worker=w=tgbot.Worker(token)
        w.got.connect(lambda ups,saved,w=w:self.inbox.append((w,ups,saved)),Qt.QueuedConnection);w.status.connect(lambda t,w=w:self.botnote(w,t),Qt.QueuedConnection)
        w.start();self.drainer.start(400)
    def stopbot(self):
        if self.worker:self.worker.stop()
        self.worker=None;self.inbox=[];self.token='';self.botstate='chưa cài';self.drainer.stop()
    def botnote(self,w,t):
        if w is self.worker and t!=self.botstate:
            self.botstate=t
            if self.index==0:self.refresh(True)
            elif self.index==7:self.botlabel.setText('Trạng thái: '+t)
    def drain(self):
        # Đợi đóng hết hộp thoại rồi mới ghi, tránh đè lên thay đổi đang nhập.
        while self.inbox and not QApplication.activeModalWidget():
            w,ups,saved=self.inbox.pop(0)
            if w is not self.worker:continue
            s=copy.deepcopy(self.s);old=len(s['bot']['requests'])
            try:
                if ingest(s,ups):
                    self.store.save(s,'Bot: có khách xin vào kênh' if len(s['bot']['requests'])>old else 'Bot: cập nhật từ Telegram')
                    if self.index==0:self.refresh(True)
                    elif self.index==7 and not self.tokenbox.text():self.showpage(7)
                    if len(s['bot']['requests'])>old:QApplication.alert(self)
            except Exception:
                # Chưa lưu được thì không báo đã nhận; mở lại app sẽ lấy lại.
                self.stopbot();self.botstate='đã dừng do lỗi lưu';raise
            saved.set()
    def call(self,method,**args):
        require(self.token,'Chưa cài bot. Vào Mục khác > Bot Telegram.')
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:return tgbot.api(self.token,method,**args)
        finally:QApplication.restoreOverrideCursor()
    def ready(self,c):return bool(self.token and 0<=c<3 and self.s['bot']['chats'][c])
    def makelink(self,k,c):
        require(self.ready(c),'Kênh này chưa gắn bot. Vào Mục khác > Bot Telegram.')
        a=self.s['people'][k]['subs'].get(str(c));require(a and a['end']>today(),'Khách chưa có gói còn hạn ở kênh này')
        require(not a['joined'],'Khách đã ở trong kênh')
        url=self.call('createChatInviteLink',chat_id=self.s['bot']['chats'][c],name=k,creates_join_request=True)['invite_link']
        self.change('Tạo link mời '+k,lambda s:s['bot']['links'].__setitem__(url,dict(id=k,ch=c,at=stamp())))
        return url
    def revoke(self,c,url):
        try:self.call('revokeChatInviteLink',chat_id=self.s['bot']['chats'][c],invite_link=url)
        except tgbot.BotError:info('Chưa hủy được link cũ trên Telegram. Người bấm link đó vẫn phải chờ ông duyệt.')
    def sendlink(self,k,c):
        url=linkof(self.s,k,c) or self.makelink(k,c);p=self.s['people'][k]
        d,l=dialog('Link mời  /  '+k,620);lang=combo(langs,langs.index(p['lang']) if p['lang'] in langs else c);l.addLayout(row(lang,None))
        box=QPlainTextEdit();box.setMinimumHeight(150);l.addWidget(box)
        def render():box.setPlainText(invite[lang.currentIndex()].format(name=name(p),channel=self.s['plans'][c],link=url))
        lang.currentIndexChanged.connect(render);render()
        l.addWidget(lab('Gửi tin này cho khách qua email hoặc Ko-fi. Khách bấm link thì màn hình chính hiện “Duyệt vào kênh”.','sub'))
        def renew():
            if ask('Hủy link này và tạo link mới?'):
                d.accept();self.revoke(c,url);self.change('Hủy link mời '+k,lambda s:s['bot']['links'].pop(url,None));self.sendlink(k,c)
        l.addLayout(row(btn('Copy email khách',lambda:clip(p['email'])),btn('Đổi link khác',renew),None,btn('Copy tin nhắn',lambda:clip(box.toPlainText()),'primary')));d.exec()
    def review(self,k,c):
        p=self.s['people'][k];rs=asking(self.s,k,c);d,l=dialog('Duyệt vào kênh  /  '+k)
        l.addWidget(lab(f"{name(p)} · {p['email']}\n{self.s['plans'][c]}"))
        if len(rs)>1:l.addWidget(lab(f'Có {len(rs)} người cùng bấm link này. Hỏi lại khách trước, chỉ duyệt một người.','sub'))
        if p['tid'] and any(r['uid']!=p['tid'] for r in rs):l.addWidget(lab('Có tài khoản khác với Telegram đã lưu của khách. Kiểm tra kỹ trước khi duyệt.','sub'))
        for r in rs:
            l.addLayout(row(lab(r['name']+(' · @'+r['user'] if r['user'] else '')+' · ID '+r['uid']),None,btn('Từ chối',lambda r=r:(d.accept(),self.refuse(r)),'danger'),btn('Duyệt',lambda r=r:(d.accept(),self.accept(r)),'primary')))
        d.exec()
    def forget(self,r):self.change('Bỏ yêu cầu vào kênh '+r['id'],lambda s:s['bot'].__setitem__('requests',[x for x in s['bot']['requests'] if x!=r]))
    def answer(self,method,r):
        # True nếu Telegram đã xử lý; False nếu yêu cầu không còn.
        try:self.call(method,chat_id=self.s['bot']['chats'][r['ch']],user_id=int(r['uid']));return True
        except tgbot.BotError as e:
            if 'USER_ALREADY_PARTICIPANT' in str(e):return True
            if 'HIDE_REQUESTER_MISSING' in str(e):return False
            raise
    def accept(self,r):
        admit(copy.deepcopy(self.s),r)
        url=linkof(self.s,r['id'],r['ch']);others=[x for x in asking(self.s,r['id'],r['ch']) if x!=r]
        if not self.answer('approveChatJoinRequest',r):self.forget(r);info('Yêu cầu này không còn trên Telegram. Nhờ khách bấm lại link.');return
        self.change('Duyệt '+r['id']+' vào '+self.s['plans'][r['ch']],lambda s:admit(s,r))
        for x in others:
            try:self.answer('declineChatJoinRequest',x)
            except tgbot.BotError:info('Chưa từ chối được '+x['name']+'. Hãy từ chối tay trên Telegram.')
        if url:self.revoke(r['ch'],url)
        info(f"Đã cho {r['name']} vào {self.s['plans'][r['ch']]} và lưu Telegram vào {r['id']}.")
    def refuse(self,r):
        if ask('Từ chối '+r['name']+'?'):self.answer('declineChatJoinRequest',r);self.forget(r)
    def kick(self,k,c,j):
        p=self.s['people'][k];chat=self.s['bot']['chats'][c];uid=int(p['tid'])
        if not ask(f"Loại {k} · {name(p)} khỏi {self.s['plans'][c]}?\nTelegram: {tg(p)} · ID {p['tid']}\nBot sẽ loại ngay. Khách gia hạn thì vào lại được bằng link mới."):return
        status=self.call('getChatMember',chat_id=chat,user_id=uid)['status']
        require(status not in ('creator','administrator'),'Đây là quản trị viên của kênh, bot không loại.')
        if status not in ('left','kicked'):
            self.call('banChatMember',chat_id=chat,user_id=uid)
            try:self.call('unbanChatMember',chat_id=chat,user_id=uid,only_if_banned=True)
            except tgbot.BotError:info('Đã loại khách nhưng chưa gỡ chặn. Khi khách gia hạn, hãy gỡ chặn trong danh sách của kênh.')
        self.change('Bot loại '+k+' '+self.s['plans'][c],lambda s:complete(s,j))
    def todo(self,k,c,typ):
        if typ in entering:
            if asking(self.s,k,c):return 'Duyệt vào kênh'
            if self.ready(c):return 'Chờ khách bấm link' if linkof(self.s,k,c) else 'Gửi link mời'
        return short[typ]
    def botpage(self):
        l=self.body;b=self.s['bot'];self.botlabel=lab('Trạng thái: '+self.botstate,'brand');l.addWidget(self.botlabel)
        l.addWidget(lab('1.  Trong Telegram tìm @BotFather, gửi /newbot, đặt tên rồi copy token.\n2.  Dán token vào ô dưới và bấm Kết nối.\n3.  Thêm bot làm quản trị viên ở từng kênh VIP, bật quyền thêm thành viên và chặn người dùng.\n4.  Kênh sẽ tự hiện trong danh sách dưới. Chọn đúng kênh rồi bấm Lưu kênh. Chưa thấy kênh thì đăng một bài bất kỳ trong kênh đó.'))
        self.tokenbox=QLineEdit();self.tokenbox.setEchoMode(QLineEdit.Password);self.tokenbox.setPlaceholderText('Đã lưu token. Chỉ dán khi muốn đổi bot.' if self.token else 'Dán token từ BotFather')
        def connect():
            t=self.tokenbox.text().strip();require(re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]{30,}',t),'Token không đúng dạng. Copy lại từ BotFather.')
            me=tgbot.api(t,'getMe');tgbot.savetoken(self.store.root,t);self.startbot(t);self.showpage(7);info('Đã kết nối @'+me['username'])
        def off():
            if self.token and ask('Tắt bot và xóa token khỏi máy này?'):tgbot.droptoken(self.store.root);self.stopbot();self.showpage(7)
        l.addLayout(row(self.tokenbox,btn('Kết nối',connect,'primary'),btn('Tắt bot',off,'danger')))
        ids=['']+list(b['seen']);ids+=[x for x in b['chats'] if x and x not in ids];boxes=[]
        for i,t in enumerate(self.s['plans']):
            w=combo(['— Chưa chọn —']+[b['seen'].get(x) or x for x in ids[1:]],ids.index(b['chats'][i]));boxes.append(w);l.addLayout(row(lab(t),w))
        def save():
            chosen=[ids[w.currentIndex()] for w in boxes];used=[x for x in chosen if x];require(used,'Chọn ít nhất một kênh');require(len(set(used))==len(used),'Mỗi gói phải là một kênh khác nhau')
            me=self.call('getMe')['id']
            for x in used:
                m=self.call('getChatMember',chat_id=x,user_id=me)
                require(m['status']=='administrator' and m.get('can_invite_users') and m.get('can_restrict_members'),(b['seen'].get(x) or x)+': bot cần là quản trị viên, có quyền thêm thành viên và chặn người dùng.')
            def put(s):
                s['bot']['chats']=chosen
                for part in ('links',):s['bot'][part]={u:v for u,v in s['bot'][part].items() if chosen[v['ch']]==b['chats'][v['ch']]}
                s['bot']['requests']=[r for r in s['bot']['requests'] if chosen[r['ch']]==b['chats'][r['ch']]]
            self.change('Gắn bot vào kênh',put);info('Đã lưu. Bot sẵn sàng dùng.')
        l.addLayout(row(None,btn('Lưu kênh',save,'primary')));l.addStretch()
        l.addWidget(lab('Token được mã hóa trên máy này, không nằm trong bản sao lưu. Không gửi token cho ai. Bot chỉ nhận yêu cầu khi app đang mở; Telegram giữ yêu cầu chờ tối đa 24 giờ.','sub'))
    def change(self,label,func):
        s=copy.deepcopy(self.s);func(s);self.store.save(s,label);self.showpage(self.index)
    def showpage(self,i):
        self.index=i;clear(self.body);l=self.body
        if i==0:
            more=QPushButton('Mục khác');more.setCursor(Qt.PointingHandCursor);menu=QMenu(more)
            for n in range(1,len(pages)):menu.addAction(pages[n],lambda n=n:self.showpage(n))
            more.setMenu(menu);l.addLayout(row(lab('TRI VIP','title'),None,more,btn('+  Khách mới',self.quick,'primary')));self.home();return
        l.addLayout(row(btn('←  Về màn hình chính',lambda:self.showpage(0)),lab(pages[i],'title'),None,btn('+  Khách mới',self.quick,'primary')))
        if i in [1,3,4]:
            self.cards=QHBoxLayout();l.addLayout(self.cards)
            self.search=QLineEdit();self.search.setPlaceholderText('Tìm tên, mã TRI, email, Telegram, giao dịch, ngày hoặc số tiền…')
            self.filter=combo(['Tất cả kênh']+self.s['plans'])
            self.period=QLineEdit(today()[:7]);self.period.setPlaceholderText('YYYY-MM');self.period.setMaximumWidth(110)
            if i!=4:l.addLayout(row(self.search,self.filter))
            else:l.addLayout(row(lab('Tháng báo cáo'),self.period,btn('Xem',self.refresh),None,self.filter))
            self.grid=table();l.addWidget(self.grid,1);self.hint=lab('','sub');l.addWidget(self.hint)
            self.search.textChanged.connect(lambda:self.refresh());self.filter.currentIndexChanged.connect(lambda:self.refresh())
            if i!=4:self.grid.cellDoubleClicked.connect(lambda *_:self.profile(self.key()))
            if i==1:l.addLayout(row(btn('Hồ sơ',lambda:self.profile(self.key())),btn('Mở Telegram',self.telegram),btn('Soạn tin',self.message),btn('Thêm hồ sơ',self.edit),None,btn('Tặng VIP',lambda:self.payment(self.key(),self.channel(),True)),btn('Thu tiền / Gia hạn',lambda:self.payment(self.key(),self.channel()),'primary')))
            if i==3:l.addLayout(row(btn('Xem hồ sơ',lambda:self.profile(self.key())),btn('Ghi nhận hoàn tiền',self.reimburse,'danger'),None,btn('Xuất Excel',self.xlsx)))
            if i==4:l.addLayout(row(None,btn('Xuất Excel',self.xlsx)))
            self.refresh()
        elif i==2:self.importer()
        elif i==5:self.messages()
        elif i==7:self.botpage()
        else:self.settings()
    def home(self):
        l=self.body;self.summary=lab('','sub');l.addWidget(self.summary)
        self.search=QLineEdit();self.search.setPlaceholderText('Tìm khách: tên, email, Telegram…');l.addWidget(self.search)
        self.grid=table();l.addWidget(self.grid,1);self.hint=lab('','sub');l.addWidget(self.hint)
        self.search.textChanged.connect(lambda:self.refresh());self.grid.cellDoubleClicked.connect(lambda *_:self.profile(self.key()))
        l.addLayout(row(btn('Mở Telegram',self.telegram),btn('Soạn tin',self.message),btn('Link mời',lambda:self.sendlink(*selected(self.grid,self.keys)[:2])),btn('Gia hạn',lambda:self.quick(*selected(self.grid,self.keys)[:2])),btn('Đánh dấu hàng tháng',self.monthly),None,btn('Xong việc này',self.finish,'primary')))
        self.refresh()
    def monthly(self):
        k,c,_=selected(self.grid,self.keys);a=self.s['people'][k]['subs'].get(str(c));require(a,'Khách chưa có gói')
        on=not a.get('auto')
        if ask(f"{name(self.s['people'][k])} · {self.s['plans'][c]}\n"+('Đánh dấu khách đăng ký hàng tháng trên Ko-fi? Tới kỳ tool chỉ nhắc ông kiểm tra Ko-fi.' if on else 'Bỏ dấu hàng tháng?')):
            self.change(('Đánh dấu' if on else 'Bỏ dấu')+' hàng tháng '+k,lambda s:s['people'][k]['subs'][str(c)].__setitem__('auto',on))
    def checkkofi(self,k,c):
        b=QMessageBox(self);b.setWindowTitle('Kiểm tra Ko-fi');b.setTextFormat(Qt.PlainText);p=self.s['people'][k]
        b.setText(f"{name(p)} · {p['email']}\nMở Ko-fi xem kỳ {p['subs'][str(c)]['end']} đã thu tiền chưa?")
        yes=b.addButton('Đã thu tiền',QMessageBox.YesRole);no=b.addButton('Khách đã hủy',QMessageBox.NoRole);later=b.addButton('Để sau',QMessageBox.RejectRole)
        b.setDefaultButton(later);b.setEscapeButton(later);b.exec()
        if b.clickedButton()==yes:self.quick(k,c)
        elif b.clickedButton()==no:self.change('Khách hủy hàng tháng '+k,lambda s:s['people'][k]['subs'][str(c)].__setitem__('auto',False))
    def homerows(self):
        # Mọi khách trên một danh sách: việc cần làm lên đầu, rồi đến khách sắp hết hạn.
        s=self.s;query=self.search.text().strip().lower().lstrip('@');jobs={(j[0],j[1]):j for j in tasks(s)};out=[];active=set()
        for k,p in s['people'].items():
            for c,a in (p['subs'] or {'-1':{}}).items():
                c=int(c);j=jobs.get((k,c));live=bool(a) and a['end']>today()
                if live:active.add(k)
                if not (j or live or query):continue
                r=[self.todo(k,c,j[2]) if j else '—',name(p),s['plans'][c] if a else '—',('Hàng tháng' if a.get('auto') else 'Mua lẻ') if a else '—',tg(p),a.get('end','—'),(f"{(date.fromisoformat(a['end'])-now().date()).days} ngày" if live else 'Tới kỳ thu' if a.get('auto') else 'Đã hết hạn') if a else 'Chưa có gói']
                if query and query not in (' '.join(r)+' '+k+' '+' '.join(str(p[f]) for f in ('email','tid','user','display','note'))).lower():continue
                out.append((0 if r[0]=='Duyệt vào kênh' else 1 if j else 2,a.get('end','9999'),k,c,j,r))
        out.sort(key=lambda x:x[:4])
        month=today()[:7];net=sum(t['amt'] for t in s['tx'] if t['at'].startswith(month))-sum(a['amt'] for t in s['tx'] for a in t['refunds'] if a['at'].startswith(month))
        self.summary.setText(f'{len(jobs)} việc cần làm     ·     {len(active)} khách còn hạn     ·     Tháng này thu {usd(net)}     ·     Bot: {self.botstate}')
        self.keys=[(k,c,j) for _,_,k,c,j,_ in out];return [x[-1] for x in out]
    def metrics(self,items):
        clear(self.cards)
        for title,value in items:
            b=QFrame();b.setObjectName('panel');v=QVBoxLayout(b);v.setContentsMargins(16,12,12,12)
            v.addWidget(lab(title,'sub'));v.addWidget(lab(value,'brand'));self.cards.addWidget(b,1)
    def key(self):return selected(self.grid,self.keys)[0]
    def channel(self):return selected(self.grid,self.keys)[1]
    def refresh(self,keep=False):
        if self.index==0:
            now_key=self.keys[self.grid.currentRow()][:2] if keep and 0<=self.grid.currentRow()<len(self.keys) else None
            rows=self.homerows();fill(self.grid,['Cần làm','Tên','Kênh','Loại','Telegram','Hết hạn','Còn lại'],rows)
            self.hint.setText('Làm xong trên Telegram rồi mới bấm “Xong việc này”. Nhấp đúp để mở hồ sơ.' if rows else 'Không tìm thấy khách.' if self.search.text().strip() else 'Chưa có khách. Khách trả tiền xong thì bấm “+ Khách mới”.')
            if now_key:
                pos=next((n for n,x in enumerate(self.keys) if x[:2]==now_key),None)
                if pos is not None:self.grid.selectRow(pos)
            return
        i=self.index;s=self.s;people=s['people'];ch=self.filter.currentIndex()-1;query=self.search.text().strip().lower().lstrip('@')
        prev=self.grid.currentRow();self.keys=[];rows=[]
        def add(key,c,r,item=None):
            if ch>=0 and c!=ch:return
            if query and query not in (' '.join(map(str,r))+' '+str(people.get(key,{}))).lower():return
            self.keys.append((key,c,item));rows.append(r)
        if i==1:
            headers=['Mã khách','Tên','Email Ko-fi','Telegram','Kênh','Hết hạn','Trạng thái','Quyền vào']
            active=set();soon=set();total=0
            for k,p in reversed(people.items()):
                for c,a in (p['subs'] or {'-1':{}}).items():
                    channel=int(c)
                    if ch>=0 and channel!=ch:continue
                    if a:
                        total+=1
                        if a['end']>today():
                            active.add(k)
                            if state(a).startswith('Sắp'):soon.add(k)
                    add(k,channel,[k,name(p),p['email'],tg(p),s['plans'][channel] if a else '—',a.get('end','—'),state(a) if a else 'Chưa có gói','Đã vào' if a.get('joined') else 'Chưa vào'])
            self.metrics([('Khách toàn hệ thống',len(people)),('Lượt đăng ký',total),('Khách còn hạn',len(active)),('Sắp hết hạn',len(soon))])
            hint='Mỗi kênh một dòng. Nhấp đúp để xem toàn bộ hồ sơ và lịch sử.'
        elif i==3:
            headers=txhead
            for t,r in zip(reversed(s['tx']),records(s)):add(t['id'],t['ch'],r,t)
            hint='Hoàn tiền tại đây chỉ ghi sổ. Ông thực hiện chuyển tiền bên ngoài ứng dụng.'
        else:
            month=self.period.text().strip();require(re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',month),'Nhập tháng theo YYYY-MM')
            headers=['Kênh','Lượt thu','Tổng thu USD','Hoàn trong tháng','Sau hoàn tiền']
            gross=returns=0
            for c,title in enumerate(s['plans']):
                if ch>=0 and ch!=c:continue
                ts=[t for t in s['tx'] if t['ch']==c and not t['gift']]
                collected=[t['amt'] for t in ts if t['at'].startswith(month)]
                back=sum(a['amt'] for t in ts for a in t['refunds'] if a['at'].startswith(month))
                gross+=sum(collected);returns+=back;rows.append([title,len(collected),usd(sum(collected)),usd(back),usd(sum(collected)-back)])
            self.metrics([('Thu trong tháng',usd(gross)),('Hoàn trong tháng',usd(returns)),('Sau hoàn tiền',usd(gross-returns)),('Lũy kế sau hoàn',usd(sum(balance(t) for t in s['tx'] if ch<0 or t['ch']==ch)))])
            hint='Chưa trừ phí Ko-fi và phí thanh toán. Tiền hoàn tính theo ngày ghi nhận hoàn, giờ Việt Nam.'
            pass
        fill(self.grid,headers,rows);self.hint.setText(f'{len(rows)} dòng   ·   '+hint)
        if keep and 0<=prev<len(rows):self.grid.selectRow(prev)
    def quick(self,key=None,c=0):
        d,l=dialog('Gia hạn  /  '+key if key else 'Khách mới');f=form(l)
        mail=QLineEdit();mail.setPlaceholderText('Email khách dùng để trả tiền');nm=QLineEdit()
        tele=QLineEdit();tele.setPlaceholderText('Để trống nếu dùng link mời của bot')
        channel=combo(self.s['plans']);plan=combo(['1 tháng','3 tháng']);amt=QLineEdit();ref=QLineEdit();paid=QLineEdit(now().strftime('%d/%m/%Y'))
        for t,w in [('Email Ko-fi',mail),('Tên khách',nm),('Telegram',tele),('Kênh VIP',channel),('Gói',plan),('Số tiền USD',amt),('Ngày trả tiền',paid),('Mã giao dịch Ko-fi',ref)]:f.addRow(t,w)
        joined=QCheckBox('Tôi đã thêm khách vào kênh Telegram');l.addWidget(joined)
        auto=QCheckBox('Khách đăng ký hàng tháng trên Ko-fi');l.addWidget(auto)
        l.addWidget(lab('Kiểm tra tiền trong Ko-fi trước. Khách cũ thì nhập cùng email, tool tự cộng thêm hạn.','sub'))
        if key:
            p=self.s['people'][key];mail.setText(p['email']);nm.setText(p['name']);nm.setReadOnly(True);channel.setCurrentIndex(max(c,0))
            tele.setText('@'+p['user'] if p['user'] else p['tid'] or p['display'])
        def access():
            # Kênh có bot thì khách vào bằng link, không cần tick sẵn.
            old=self.s['people'][key]['subs'].get(str(channel.currentIndex()),{}) if key else {}
            joined.setChecked(old.get('joined',False) or not self.ready(channel.currentIndex()))
        channel.currentIndexChanged.connect(access);access()
        def suggest():amt.setText(f"{price(self.s,channel.currentIndex(),[1,3][plan.currentIndex()])/100:.2f}")
        channel.currentIndexChanged.connect(suggest);plan.currentIndexChanged.connect(suggest);suggest()
        a=self.s['people'][key]['subs'].get(str(c),{}) if key else {}
        if a.get('auto'):
            # Khách hàng tháng: điền sẵn số tiền kỳ trước, ngày tới kỳ và mã tự đặt.
            auto.setChecked(True);due=min(a['end'],today());paid.setText(date.fromisoformat(due).strftime('%d/%m/%Y'))
            last=next((t for t in reversed(self.s['tx']) if t['id']==key and t['ch']==c and not t['gift']),None)
            if last:amt.setText(f"{last['amt']/100:.2f}")
            ref.setText(f"KOFI-{key}-{c+1}-{a['end']}")
        def save():
            c=channel.currentIndex();s=copy.deepcopy(self.s);old=key or find(s,mail.text(),tele.text())
            k=quick(s,nm.text(),mail.text(),tele.text(),c,[1,3][plan.currentIndex()],cents(amt.text()),ref.text(),joined.isChecked(),key,auto.isChecked(),stamp() if when(paid.text(),7,'DMY')[:10]==today() else when(paid.text(),7,'DMY'))
            end=s['people'][k]['subs'][str(c)]['end']
            if old and not ask(f'{k} · {name(s["people"][k])} là khách cũ.\nGhi thêm {plan.currentText()} {channel.currentText()}, hạn mới {end}?'):return
            self.store.save(s,('Gia hạn nhanh ' if old else 'Khách mới ')+k+' '+ref.text().strip());d.accept();self.showpage(0)
            info(f'Đã lưu {k} · {name(s["people"][k])}\n{channel.currentText()} · hết hạn {end}')
            if self.ready(c) and end>today() and not s['people'][k]['subs'][str(c)]['joined']:self.sendlink(k,c)
        l.addLayout(row(None,btn('Lưu',save,'primary')));d.exec()
    def edit(self,key=None):
        p=self.s['people'].get(key,{})
        d,l=dialog('Hồ sơ '+key if key else 'Thêm khách hàng');f=form(l);fields={}
        for k,t in [('name','Tên khách hàng'),('email','Email Ko-fi'),('country','Quốc gia'),('tid','Telegram ID'),('user','@username'),('display','Tên hiển thị / danh bạ'),('note','Ghi chú')]:
            fields[k]=QLineEdit(p.get(k,''));f.addRow(t,fields[k])
        lang=combo(langs,langs.index(p['lang']) if p.get('lang') in langs else 0);f.addRow('Ngôn ngữ',lang)
        l.addWidget(lab('Thay email hoặc thông tin Telegram sẽ yêu cầu xác minh lại. Không lưu mật khẩu hoặc thông tin thẻ.','sub'))
        def save():
            s=copy.deepcopy(self.s);k=person(s,dict({n:w.text() for n,w in fields.items()},lang=lang.currentText()),key)
            self.store.save(s,('Sửa ' if key else 'Thêm ')+k);d.accept();self.showpage(1);self.profile(k)
        l.addLayout(row(None,btn('Lưu hồ sơ',save,'primary')));d.exec()
    def profile(self,k):
        p=self.s['people'][k];d,l=dialog(k+'  /  '+name(p),850)
        l.addWidget(lab('   ·   '.join([p['email'],p['country'],p['lang'],tg(p),'ID '+p['tid'],p['display']])+'\n'+p['note']))
        def go(fn):d.accept();fn()
        def confirm():
            if ask('Đã đối chiếu giao dịch và xác nhận đúng người nhận VIP?'):
                d.accept();self.change('Xác minh '+k,lambda s:verify(s['people'][k]))
        l.addLayout(row(btn('Sửa hồ sơ',lambda:go(lambda:self.edit(k))),btn('Copy tên danh bạ',lambda:clip(k+' | '+name(p))),btn('Copy email',lambda:clip(p['email'])),btn('Mở Telegram',lambda:self.telegram(k)),lab('Đã xác minh','sub') if p['verified'] else btn('Xác minh liên kết',confirm)))
        def access(c):
            a=p['subs'][str(c)]
            if not a['joined']:require(p['verified'] and a['end']>today(),'Cần xác minh và gói còn hạn')
            if ask('Xác nhận trạng thái thực tế đã thay đổi trên Telegram cho '+self.s['plans'][c]+'?'):
                d.accept()
                def toggle(s):
                    b=s['people'][k]['subs'][str(c)];b['joined']=not b['joined'];b['ever']=True
                self.change('Cập nhật quyền '+k+' '+self.s['plans'][c],toggle)
        for c,title in enumerate(self.s['plans']):
            a=p['subs'].get(str(c));h=row(lab(title),lab((a['end']+'  ·  '+state(a)) if a else 'Chưa đăng ký','sub'),None)
            if a:h.addWidget(btn('Ghi đã loại' if a['joined'] else 'Ghi đã thêm',lambda c=c:access(c)))
            h.addWidget(btn('Tin nhắn',lambda c=c:self.message(k,c)))
            h.addWidget(btn('Tặng',lambda c=c:go(lambda:self.payment(k,c,True))))
            h.addWidget(btn('+1 tháng',lambda c=c:go(lambda:self.payment(k,c)),'primary'));l.addLayout(h)
        ts=[t for t in self.s['tx'] if t['id']==k]
        l.addWidget(lab(f'{len(ts)} giao dịch   ·   Sau hoàn tiền {usd(sum(balance(t) for t in ts))}'))
        g=table();fill(g,txhead,[r for r in records(self.s) if r[1]==k]);l.addWidget(g);d.exec()
    def payment(self,k,c,gift=False):
        d,l=dialog(('Tặng VIP  /  ' if gift else 'Ghi nhận thanh toán  /  ')+k)
        f=form(l);channel=combo(self.s['plans'],max(c,0));f.addRow('Kênh VIP',channel)
        period=combo(['1 tháng','3 tháng','6 tháng','12 tháng']+(['Số ngày tùy chọn'] if gift else []));f.addRow('Kỳ hạn',period)
        days=QSpinBox();days.setRange(1,3650);days.setValue(7)
        at=QLineEdit(stamp());amt=QLineEdit();ref=QLineEdit()
        if gift:f.addRow('Ngày (khi chọn tùy chỉnh)',days)
        else:
            f.addRow('Số thực thu USD',amt);f.addRow('Mã giao dịch Ko-fi',ref)
        f.addRow('Ngày giờ VN',at)
        note=lab('','sub');l.addWidget(note)
        def suggest():
            i=channel.currentIndex();m=[1,3,6,12,0][period.currentIndex()]
            amt.setText(f"{price(self.s,i,m)/100:.2f}")
            a=self.s['people'][k]['subs'].get(str(i),{});note.setText('Hạn hiện tại: '+a.get('end','Chưa có')+'. Còn hạn thì cộng dồn. Hết hạn thì tính từ ngày thanh toán. Kiểm tra số tiền trước khi lưu.')
        channel.currentIndexChanged.connect(suggest);period.currentIndexChanged.connect(suggest);suggest()
        def save():
            s=copy.deepcopy(self.s);m=[1,3,6,12,0][period.currentIndex()]
            pay(s,k,channel.currentIndex(),when(at.text()),0 if gift else cents(amt.text()),ref.text(),m,days.value() if not m else 0,gift)
            if ask(f"{k} · {channel.currentText()} · {usd(s['tx'][-1]['amt'])}\nHết hạn {s['people'][k]['subs'][str(channel.currentIndex())]['end']}. Xác nhận ghi sổ?"):
                d.accept();self.store.save(s,('Tặng ' if gift else 'Thu ')+k+' '+s['tx'][-1]['ref']);self.showpage(0)
        l.addLayout(row(None,btn('Kiểm tra và lưu',save,'primary')));d.exec()

    def reimburse(self):
        k,c,t=selected(self.grid,self.keys);left=balance(t);require(left>0,'Giao dịch không còn tiền để hoàn')
        x,ok=QInputDialog.getText(self,'Ghi nhận hoàn tiền',k+' · '+self.s['plans'][c]+' · '+t['ref']+'\nĐã hoàn bên ngoài bao nhiêu USD?',text=f'{left/100:.2f}')
        if not ok:return
        n=cents(x);require(0<n<=left,'Số hoàn không hợp lệ')
        remove=False
        if n==left:
            a=self.s['people'][k]['subs'][str(c)]
            remove=ask('Hoàn toàn phần. Đưa khách vào danh sách cần loại khỏi '+self.s['plans'][c]+' ngay không?\nNếu chọn Có, quyền của cả kênh sẽ kết thúc hôm nay, kể cả kỳ trả trước đến '+a['end']+'. Chọn Không để giữ hạn.')
        if ask(f'Ghi nhận đã hoàn {usd(n)} cho {k}?\n'+('Chấm dứt quyền kênh này.' if remove else 'Giữ nguyên hạn.')):
            self.change('Hoàn '+t['ref']+' '+usd(n),lambda s:refund(s,next(a for a in s['tx'] if a['ref']==t['ref']),n,remove))
    def telegram(self,key=None):
        k=key or self.key();p=self.s['people'][k]
        if not p['tid'] and not p['user']:clip(k);info('Đã copy '+k+'. Tìm mã này trong danh bạ đã lưu.');return
        url='tg://user?id='+p['tid'] if p['tid'] else 'tg://resolve?domain='+p['user']
        if not QDesktopServices.openUrl(QUrl(url)):clip(tg(p));info('Không mở được. Đã sao chép '+tg(p))
    def finish(self):
        k,c,j=selected(self.grid,self.keys);require(j,'Khách này chưa có việc cần làm.');typ=j[2]
        if typ=='Kiểm tra Ko-fi':self.checkkofi(k,c);return
        if typ in entering and asking(self.s,k,c):self.review(k,c);return
        if typ in entering and self.ready(c):self.sendlink(k,c);return
        if typ in ('Cần loại khỏi kênh','Loại sau hoàn tiền') and self.ready(c) and self.s['people'][k]['tid']:self.kick(k,c,j);return
        if typ=='Chờ liên kết':self.profile(k);return
        p=self.s['people'][k];extra=[self.s['plans'][int(i)] for i,a in p['subs'].items() if int(i)!=c and a['end']>today()]
        text=f"{typ}   /   {k} · {name(p)}\nChỉ xử lý {self.s['plans'][c]}."
        if extra:text+='\nGiữ nguyên quyền tại '+', '.join(extra)
        if ask(text+'\nĐã xử lý thủ công trên Telegram?'):self.change(typ+' '+k+' '+self.s['plans'][c],lambda s:complete(s,j))
    def message(self,k=None,c=None):
        j=None
        if not k:k,c,j=selected(self.grid,self.keys)
        c=max(c,0);p=self.s['people'][k];a=p['subs'].get(str(c),{})
        d,l=dialog('Soạn tin  /  '+k,630)
        idx=0
        if j:idx={'Chờ liên kết':7,'Nhắc 3 ngày':2,'Nhắc 1 ngày':3,'Cần loại khỏi kênh':4,'Loại sau hoàn tiền':4,'Cần thêm lại':5}.get(j[2],0)
        lang=combo(langs,langs.index(p['lang']) if p['lang'] in langs else c);kind=combo(kinds,idx)
        l.addLayout(row(lang,kind));box=QPlainTextEdit();l.addWidget(box)
        t=next((x for x in reversed(self.s['tx']) if x['id']==k and x['ch']==c),None)
        def render():
            v=self.s['templates'][lang.currentIndex()][kind.currentIndex()]
            if kind.currentIndex()==2 and a and a['end']==extend(today(),0,2):v=v.replace('3 days','2 days').replace('3 dias','2 dias').replace('3 días','2 días')
            box.setPlainText(v.format(name=name(p),channel=self.s['plans'][c],end=a.get('end','—'),amount=usd(t['amt'] if t else 0),contact=self.s['contact'] or '[Telegram]'))
        lang.currentIndexChanged.connect(render);kind.currentIndexChanged.connect(render);render()
        l.addWidget(lab('Kiểm tra nội dung trước khi gửi. Ứng dụng chỉ sao chép văn bản.','sub'))
        def copytext():
            require('[Telegram]' not in box.toPlainText(),'Điền liên hệ Telegram trong Cài đặt hoặc sửa trực tiếp nội dung.')
            clip(box.toPlainText())
        l.addLayout(row(btn('Copy email khách',lambda:clip(p['email'])),None,btn('Copy nội dung',copytext,'primary')))
        if idx==7:
            token='mail|'+j[-1]
            if token in self.s['done']:l.addWidget(lab('Đã ghi nhận gửi email. Vẫn chờ liên kết.'))
            else:
                def sent():
                    d.accept();self.change('Đã nhắc email '+k,lambda s:s['done'].append(token))
                l.addWidget(btn('Đánh dấu đã gửi email',sent))
        d.exec()
    def messages(self):
        l=self.body;lang=combo(langs);kind=combo(kinds)
        l.addLayout(row(lang,kind,None));l.addWidget(lab('Biến có thể dùng:   {name}     {channel}     {end}     {amount}     {contact}','sub'))
        box=QPlainTextEdit();l.addWidget(box)
        def load():box.setPlainText(self.s['templates'][lang.currentIndex()][kind.currentIndex()])
        def save():
            from string import Formatter
            text=box.toPlainText().strip();require(text,'Không được để trống')
            for _,field,spec,conv in Formatter().parse(text):require(field in (None,'name','channel','end','amount','contact') and not spec and not conv,'Biến không hợp lệ')
            self.change('Sửa mẫu '+kind.currentText()+' '+lang.currentText(),lambda s:s['templates'][lang.currentIndex()].__setitem__(kind.currentIndex(),text))
        lang.currentIndexChanged.connect(load);kind.currentIndexChanged.connect(load);load()
        l.addLayout(row(btn('Nạp mẫu gốc',lambda:box.setPlainText(templates[lang.currentIndex()][kind.currentIndex()])),None,btn('Lưu mẫu',save,'primary')))
    def xlsx(self):
        path,_=QFileDialog.getSaveFileName(self,'Xuất toàn bộ dữ liệu','TRI-'+today()+'.xlsx','Excel (*.xlsx)')
        if path:export(self.s,path);info('Đã xuất '+path)
    def importer(self):
        l=self.body
        l.addWidget(lab('Nhập từng kênh và kỳ hạn. Chỉ dùng giao dịch thành công bằng USD. Không dùng danh sách tổng hợp.','sub'))
        enc=combo(['utf-8-sig','utf-16','cp1252']);sep=combo(['Tự nhận diện','Dấu phẩy','Chấm phẩy','Tab'])
        def openfile():
            path,_=QFileDialog.getOpenFileName(self,'Chọn file Ko-fi','','CSV (*.csv *.tsv *.txt)')
            if path:self.mapping(loadcsv(path,enc.currentText(),['',',',';','\t'][sep.currentIndex()]))
        l.addLayout(row(enc,sep,btn('Chọn CSV Ko-fi',openfile,'primary'),None))
        l.addSpacing(16);l.addWidget(lab('Trước khi nhập','brand'))
        l.addWidget(lab('1    Chọn cột theo tiêu đề file. Kiểm tra múi giờ và định dạng ngày.\n\n2    So khớp bằng email, kiểm tra mã giao dịch và gói VIP. Khách mới sẽ chờ liên kết Telegram.\n\n3    Xem trước rồi xác nhận. Tool tự sao lưu trước khi ghi. Dòng lỗi hoặc trùng mã sẽ bị bỏ qua.'))
        l.addStretch()
        def undo():
            if ask('Hoàn tác lần nhập CSV vừa rồi?'):self.store.undo();self.showpage(2);info('Đã hoàn tác')
        l.addWidget(lab('Chỉ hoàn tác trực tiếp khi lần ghi gần nhất là nhập CSV. Sau đó cần dùng bản sao lưu.','sub'))
        l.addLayout(row(btn('Hoàn tác lần nhập',undo,'danger'),None))
    def mapping(self,rows):
        d,l=dialog('Đối chiếu cột CSV',880);labels=['— Bỏ trống —']+[f'{i+1} · {h}' for i,h in enumerate(rows[0])]
        g=QGridLayout();l.addLayout(g);w={}
        for i,(k,t) in enumerate([('ref','Mã giao dịch *'),('email','Email *'),('at','Ngày thanh toán *'),('amt','Số tiền USD *'),('name','Tên khách'),('currency','Tiền tệ'),('status','Trạng thái'),('tier','Tên gói')]):
            w[k]=combo(labels);w[k].setMaximumWidth(270);g.addWidget(lab(t),i//2,i%2*2);g.addWidget(w[k],i//2,i%2*2+1)
        status=QLineEdit();status.setPlaceholderText('Giá trị thành công trong CSV')
        channel=combo(self.s['plans']);months=combo(['1 tháng','3 tháng','6 tháng','12 tháng']);zone=combo(['Nguồn UTC','Nguồn UTC+7']);fmt=combo(['YYYY-MM-DD','DD/MM/YYYY','MM/DD/YYYY'])
        l.addLayout(row(channel,months,zone,fmt,status));l.addWidget(lab('Giờ có sẵn độ lệch UTC được ưu tiên. Tên gói nếu chọn phải trùng tên kênh trong Cài đặt.','sub'))
        tab=table();l.addWidget(tab);fill(tab,rows[0],rows[1:4])
        def view():
            cols={k:a.currentIndex()-1 for k,a in w.items()}
            used=[i for i in cols.values() if i>=0]
            require(min(cols[k] for k in ['ref','email','at','amt'])>=0 and len(set(used))==len(used),'Chọn đủ cột bắt buộc, mỗi cột một lần')
            s,out=preview(self.s,rows,cols,channel.currentIndex(),[1,3,6,12][months.currentIndex()],zone.currentIndex()*7,['ISO','DMY','MDY'][fmt.currentIndex()],status.text().strip())
            n=len(s['tx'])-len(self.s['tx']);v,b=dialog(f'{channel.currentText()}  /  {n} hợp lệ, {len(out)-n} bỏ qua',960)
            t=table();b.addWidget(t);fill(t,['Dòng','Mã','Email','Giờ Việt Nam','USD','Kết quả'],out);v.resize(1080,570)
            ok=QCheckBox('Tôi đã đối chiếu từng khoản, đúng kênh, kỳ hạn, trạng thái thành công và USD.');b.addWidget(ok)
            def commit():
                require(n and ok.isChecked(),'Cần giao dịch hợp lệ và xác nhận đối chiếu')
                self.store.save(s,f'Nhập CSV {n} giao dịch · '+channel.currentText(),True);v.accept();d.accept();self.showpage(0)
            b.addLayout(row(btn('Quay lại',v.reject),None,btn('Nhập '+str(n)+' giao dịch',commit,'primary')));v.exec()
        l.addLayout(row(None,btn('Xem trước',view,'primary')));d.exec()
    def settings(self):
        l=self.body;l.addWidget(lab('Tên kênh, giá gói 1 tháng và giá gói 3 tháng (USD). Đổi tên sẽ cập nhật nhãn trong cả lịch sử.','sub'))
        names=[];prices=[];prices3=[]
        for i,t in enumerate(langs):
            a=QLineEdit(self.s['plans'][i]);b=QLineEdit(self.s['prices'][i]);e=QLineEdit(self.s['prices3'][i]);names.append(a);prices.append(b);prices3.append(e);l.addLayout(row(lab(t),a,lab('1 tháng'),b,lab('3 tháng'),e))
        contact=QLineEdit(self.s['contact']);contact.setPlaceholderText('@username hỗ trợ, không dùng link Storage')
        def save():
            def apply(s):
                s['plans']=[a.text().strip() for a in names];require(all(s['plans']) and len(set(x.lower() for x in s['plans']))==3,'Tên gói phải khác nhau')
                s['prices']=[f'{cents(a.text())/100:.2f}' for a in prices];s['prices3']=[f'{cents(a.text())/100:.2f}' for a in prices3];s['contact']=contact.text().strip()
            self.change('Sửa cấu hình',apply)
        l.addLayout(row(lab('Liên hệ Telegram'),contact,btn('Lưu cài đặt',save,'primary')))
        l.addWidget(lab('Sao lưu  /  SQLite','brand'));l.addWidget(lab('Dữ liệu: '+str(self.store.root)+'\nBản sao mỗi ngày khi mở ứng dụng: '+str(self.store.backdir)+'\nTệp chứa thông tin khách, chưa mã hóa. Chỉ chọn thư mục riêng tư đã đồng bộ.','sub'))
        def choose():
            path=QFileDialog.getExistingDirectory(self,'Chọn thư mục riêng tư trên máy hoặc Drive')
            if path:
                old=self.store.backdir;self.store.backdir=Path(path)
                try:self.store.backup();(self.store.root/'backup.txt').write_text(path,'utf8')
                except Exception:self.store.backdir=old;raise
                self.showpage(6)
        def restore():
            path,_=QFileDialog.getOpenFileName(self,'Khôi phục',str(self.store.backdir),'TRI (*.json)')
            if path and ask('Thay dữ liệu hiện tại bằng bản sao đã chọn? Tool lưu bản hiện tại trước khi thay.'):
                self.store.restore(path);self.showpage(0)
        l.addLayout(row(btn('Chọn thư mục',choose),btn('Sao lưu ngay',lambda:info(self.store.backup())),btn('Khôi phục',restore),None,btn('Xuất Excel',self.xlsx)))
        l.addWidget(lab('Lịch sử thao tác','sub'));t=table();fill(t,['Giờ Việt Nam','Thao tác'],self.s['log'][::-1]);l.addWidget(t,1)
def main():
    app=QApplication(sys.argv);app.setStyle('Fusion');app.setStyleSheet(style)
    root=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'TRI VIP Manager';root.mkdir(exist_ok=True,parents=True)
    lock=QLockFile(str(root/'manager.lock'))
    if not lock.tryLock(100):info('TRI VIP Manager đang mở.');return
    def err(typ,e,tb):
        with (root/'errors.log').open('a',encoding='utf8') as log:traceback.print_exception(typ,e,tb,file=log)
        QMessageBox.warning(app.activeWindow(),'Kiểm tra dữ liệu',str(e)[:500])
    sys.excepthook=err
    store=Store(root);w=Main(store);w.resize(min(1080,app.primaryScreen().availableGeometry().width()-40),min(700,app.primaryScreen().availableGeometry().height()-70));w.show();QTimer.singleShot(300,w.tick)
    try:w.startbot(tgbot.loadtoken(root))
    except tgbot.BotError as e:w.botstate='cần nhập lại token';w.refresh();info(e)
    app.exec();w.stopbot();store.db.close();lock.unlock()
if __name__=='__main__':main()


