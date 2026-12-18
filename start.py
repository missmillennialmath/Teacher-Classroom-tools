from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import secrets, socket, webbrowser, threading, time, base64
code=f'{secrets.randbelow(1000000):06d}'; token=secrets.token_urlsafe(32); frame=b''; version=0; attempts={}; lock=threading.Lock()
root=Path(__file__).resolve().parent
try:
 s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.connect(('192.0.2.1',80));ip=s.getsockname()[0];s.close()
except OSError: ip=socket.gethostbyname(socket.gethostname())
page=f'''<!doctype html><meta name="viewport" content="width=device-width"><title>Notespace Live Display</title><style>body{{margin:0;background:#241c20;color:#fff;font:18px system-ui}}header{{padding:16px;background:#754858;display:flex;gap:20px;align-items:center;flex-wrap:wrap}}img{{width:100%;height:calc(100vh - 110px);object-fit:contain}}button{{padding:10px}}#msg{{padding:20px}}</style><header><b>Miss J’s Notespace · Live Display</b><span>Tablet: http://{ip}:8765/tablet</span><strong>Code: {code}</strong><button onclick="document.documentElement.requestFullscreen()">Full screen</button><button onclick="document.querySelector('header').style.display='none'">Hide pairing details</button></header><div id="msg">Waiting for tablet… (refresh to restore pairing details)</div><img id="view" hidden><script>let v=0;async function poll(){{try{{let r=await fetch('/latest?v='+v,{{cache:'no-store'}});if(r.ok&&r.status!==204){{v=Number(r.headers.get('X-Version'));let u=URL.createObjectURL(await r.blob());let im=document.getElementById('view');let old=im.src;im.src=u;im.hidden=false;document.getElementById('msg').hidden=true;if(old.startsWith('blob:'))URL.revokeObjectURL(old);}}}}catch(e){{}}setTimeout(poll,125)}}poll()</script>'''
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a): pass
 def reply(self,status,data=b'',kind='text/plain',headers={}):
  self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)))
  for k,v in headers.items():self.send_header(k,str(v))
  self.end_headers();self.wfile.write(data)
 def do_GET(self):
  if self.path=='/':
   if self.client_address[0]!='127.0.0.1':return self.reply(403,b'Open display on laptop only.')
   return self.reply(200,page.encode(),'text/html; charset=utf-8')
  if self.path=='/tablet':return self.reply(200,(root/'Notespace.html').read_bytes(),'text/html; charset=utf-8')
  if self.path.startswith('/latest?v=') and self.client_address[0]=='127.0.0.1':
   with lock:
    return self.reply(204) if not frame or self.path.split('=')[-1]==str(version) else self.reply(200,frame,'image/jpeg',{'X-Version':version})
  self.reply(404)
 def do_POST(self):
  global frame,version
  try:n=int(self.headers.get('Content-Length','0'))
  except ValueError:return self.reply(400)
  if n<0 or n>4000000:return self.reply(413)
  if self.path=='/pair':
   if n>32:return self.reply(400)
   with lock:
    now=time.monotonic();a=[t for t in attempts.get(self.client_address[0],[]) if now-t<60];attempts[self.client_address[0]]=a
    if len(a)>=5:return self.reply(429)
    a.append(now)
   return self.reply(200,token.encode()) if secrets.compare_digest(self.rfile.read(n),code.encode()) else self.reply(403)
  if self.path=='/frame' and secrets.compare_digest(self.headers.get('X-Session',''),token):
   try:
    raw=self.rfile.read(n);assert raw.startswith(b'data:image/jpeg;base64,');data=base64.b64decode(raw.split(b',',1)[1],validate=True);assert data.startswith(b'\xff\xd8')
   except Exception:return self.reply(400)
   with lock:frame=data;version+=1
   return self.reply(200)
  self.reply(403)
server=ThreadingHTTPServer(('0.0.0.0',8765),Handler)
print(f'Laptop: http://127.0.0.1:8765/\nTablet: http://{ip}:8765/tablet\nCode: {code}\nKeep this window open. Ctrl+C stops the session.')
threading.Timer(.5,lambda:webbrowser.open('http://127.0.0.1:8765/')).start()
try:server.serve_forever()
except KeyboardInterrupt:server.server_close()
