import argparse, json, uuid, datetime, urllib.request, urllib.error
from pathlib import Path
URL='http://127.0.0.1:18746'
def request(data=None):
    payload=json.dumps(data,ensure_ascii=False).encode() if data else None
    req=urllib.request.Request(URL+'/api',payload,{'Origin':URL,'Content-Type':'application/json'})
    try:
        return json.load(urllib.request.urlopen(req,timeout=15))
    except urllib.error.HTTPError as e:
        raise SystemExit('Version conflict: reload and review.' if e.code==409 else str(e))
    except urllib.error.URLError:
        raise SystemExit('Start the local server with Start.bat first.')
def run():
    ap=argparse.ArgumentParser(description='Preview new experiments. Only --apply writes.')
    ap.add_argument('batch',nargs='?',type=Path)
    ap.add_argument('--apply',action='store_true')
    args=ap.parse_args()
    db=request()
    def key(x):
        return tuple(v.strip().lower() for v in (x.get('project',''),x.get('domain') or '待归类',x.get('branch') or '待归类',x.get('topic') or x.get('group') or '',x.get('title','')))
    existing={key(x) for x in db['experiments']}
    if not args.batch:
        for x in db['experiments']:print(x['id'],*key(x),sep=' / ')
        return
    rows=json.loads(args.batch.read_text('utf-8-sig'))
    allowed=set('project domain branch topic group title status aim config code result summary next log partners interaction'.split())
    if not isinstance(rows,list) or not rows:raise SystemExit('Expected a nonempty JSON array')
    new=[]
    for i,item in enumerate(rows,1):
        if not isinstance(item,dict) or set(item)-allowed or not all(isinstance(v,str) for v in item.values()):
            raise SystemExit(f'Invalid fields: row {i}')
        x={k:v.strip() for k,v in item.items()}
        if any(x.get(k) for k in ('domain','branch','topic')):
            if not all(x.get(k) for k in ('domain','branch','topic')):
                raise SystemExit(f'Incomplete hierarchy: row {i}')
            x['group']=x.get('group') or x['topic']
        elif x.get('group') and any(all(y.get(k,'').strip().lower()==x.get(k,'').lower() for k in ('project','group','title')) for y in db['experiments']):
            print('SKIP',*key(x))
            continue
        x['status']=x.get('status') or '计划中'
        if not all(key(x)) or x['status'] not in ['计划中','进行中','已完成','已暂停']:
            raise SystemExit(f'Missing title/project/group or bad status: row {i}')
        if key(x) in existing:
            print('SKIP',*key(x))
            continue
        existing.add(key(x))
        print('ADD',*key(x))
        new.append(dict(x,id=str(uuid.uuid4()),updated=datetime.datetime.now().isoformat(timespec='seconds')))
    if args.apply and new:
        db['experiments']=new+db['experiments']
        saved=request(db)
        ids={x['id'] for x in request()['experiments']}
        if not all(x['id'] in ids for x in new):raise SystemExit('Check saved data')
        print('Saved',len(new),'revision',saved['revision'])
if __name__=='__main__':run()
