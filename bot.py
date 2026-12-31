# Kết nối Telegram Bot API. Token được mã hóa theo tài khoản Windows, không nằm trong bản sao lưu.
import ctypes,json,threading,urllib.error,urllib.request
from ctypes import wintypes
from pathlib import Path
from PySide6.QtCore import QObject,Signal
BASE='https://api.telegram.org'
class BotError(ValueError):
    def __init__(self,text,code=0):super().__init__(text);self.code=code
def api(token,method,wait=12,**args):
    # Không để lộ token trong thông báo lỗi hay nhật ký.
    try:
        req=urllib.request.Request(f'{BASE}/bot{token}/{method}',json.dumps(args).encode(),{'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=wait) as r:data=json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:data=json.loads(e.read())
        except Exception:data={}
        text=str(data.get('description','lỗi '+str(e.code)))
        if e.code in (401,404):text='Token không đúng hoặc đã bị thu hồi'
        raise BotError('Telegram: '+text,e.code) from None
    except Exception:raise BotError('Không kết nối được Telegram. Kiểm tra mạng rồi thử lại.') from None
    if not data.get('ok'):raise BotError('Telegram: '+str(data.get('description','lỗi không rõ')))
    return data['result']
class Blob(ctypes.Structure):_fields_=[('size',wintypes.DWORD),('data',ctypes.POINTER(ctypes.c_char))]
def crypt(raw,lock):
    buf=ctypes.create_string_buffer(raw,len(raw));src=Blob(len(raw),ctypes.cast(buf,ctypes.POINTER(ctypes.c_char)));out=Blob()
    fn=ctypes.windll.crypt32.CryptProtectData if lock else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(src),None,None,None,None,1,ctypes.byref(out)):raise BotError('Không đọc được token đã lưu. Hãy nhập lại token.')
    try:return ctypes.string_at(out.data,out.size)
    finally:
        free=ctypes.windll.kernel32.LocalFree;free.argtypes=[ctypes.c_void_p];free(ctypes.cast(out.data,ctypes.c_void_p))
def savetoken(root,token):Path(root,'bot.dat').write_bytes(crypt(token.encode(),True))
def loadtoken(root):
    f=Path(root,'bot.dat');return crypt(f.read_bytes(),False).decode() if f.exists() else ''
def droptoken(root):Path(root,'bot.dat').unlink(missing_ok=True)
class Worker(QObject):
    got=Signal(object,object);status=Signal(str)
    def __init__(self,token):
        super().__init__();self.token=token;self.halt=threading.Event()
        self.thread=threading.Thread(target=self.loop,daemon=True)
    def start(self):self.thread.start()
    def stop(self):self.halt.set()
    def loop(self):
        offset=0
        while not self.halt.is_set():
            try:
                ups=api(self.token,'getUpdates',40,offset=offset,timeout=25,allowed_updates=['chat_join_request','my_chat_member','channel_post'])
                if self.halt.is_set():return
                self.status.emit('đang chạy')
                if ups:
                    # Chỉ báo Telegram đã nhận sau khi cửa sổ chính lưu xong, để không mất yêu cầu.
                    saved=threading.Event();self.got.emit(ups,saved)
                    while not saved.wait(.3):
                        if self.halt.is_set():return
                    offset=ups[-1]['update_id']+1
            except BotError as e:
                if self.halt.is_set():return
                self.status.emit('đang mở ở máy khác' if e.code==409 else 'token sai' if e.code in (401,404) else 'mất kết nối, đang thử lại')
                self.halt.wait(60 if e.code in (401,404) else 8)
