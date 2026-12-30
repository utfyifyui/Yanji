from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, threading, webbrowser, sys, time, urllib.request
root = Path(__file__).resolve().parent
folder = root / 'data'
folder.mkdir(exist_ok=True)
file = folder / 'research.json'
lock = threading.Lock()
url = 'http://127.0.0.1:18746'
def read():
    return file.read_bytes() if file.exists() else (root/'starter.json').read_bytes()

class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body=b'', mime='application/json'):
        self.send_response(code)
        self.send_header('Content-Type', mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if 'http://'+self.headers.get('Host','')!=url: return self.reply(403)
        if self.path=='/': return self.reply(200,(root/'index.html').read_bytes(),'text/html')
        if self.path=='/api':
            with lock: return self.reply(200,read())
        self.reply(404)
    def do_POST(self):
        if self.path!='/api' or self.headers.get('Origin')!=url or self.headers.get('Content-Type')!='application/json': return self.reply(403)
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<=20000000: return self.reply(413)
            obj=json.loads(self.rfile.read(n))
            with lock:
                old=read()
                if obj['revision']!=json.loads(old)['revision']: return self.reply(409)
                for key in ('experiments','rules'):
                    assert isinstance(obj[key],list)
                    for row in obj[key]: assert row['title'].strip() and row['id']
                obj['revision']+=1
                body=json.dumps(obj,ensure_ascii=False,indent=2).encode()
                if file.exists():
                    (folder/f'backup-{time.time_ns()}.json').write_bytes(old)
                tmp=file.with_suffix('.tmp')
                tmp.write_bytes(body)
                tmp.replace(file)
            self.reply(200,body)
        except (ValueError,TypeError,KeyError,AssertionError,AttributeError): self.reply(400)
        except OSError: self.reply(500)
if __name__=='__main__':
    try: server=ThreadingHTTPServer(('127.0.0.1',18746),Handler)
    except OSError:
        with urllib.request.urlopen(url+'/api',timeout=2) as r:
            if 'experiments' in json.load(r): webbrowser.open(url)
        sys.exit()
    print(url,flush=True)
    if '--quiet' not in sys.argv: webbrowser.open(url)
    server.serve_forever()
