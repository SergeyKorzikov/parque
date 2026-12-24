"""Combine repeated audits by HLS fingerprint and screen distinct views for stationary rows."""
from pathlib import Path
import json,hashlib,argparse
from discover import SHA,cv,detect,rows,stationary

def merge(folders):
    registry={}
    for folder in folders:
        for r in json.loads((folder/'results.json').read_text()):
            key=r['key']
            if len(key)!=64 or any(c not in '0123456789abcdef' for c in key):raise ValueError('Bad key')
            entry=registry.setdefault(key,dict(status=[],frames={},timestamp=False))
            entry['status'].append(r['status'])
            if r['status']!='decoded':continue
            entry['timestamp'] |= r['timestamp']
            path=folder/(key+'.jpg')
            entry['frames'][hashlib.sha256(path.read_bytes()).hexdigest()]=path
    return registry

def screen(model,entries):
    if hashlib.sha256(model.read_bytes()).hexdigest()!=SHA:raise ValueError('Unexpected model')
    cv.setNumThreads(2)
    net=cv.dnn.readNet(str(model))
    for key,item in entries.items():
        frames=list(item['frames'].values())
        result=dict(key=key,attempts=item['status'],distinct=len(frames),timestamp=item['timestamp'])
        if len(frames)>=3:
            boxes=[]
            shape=None
            for path in frames:
                img=cv.imread(str(path))
                if img is None or min(img.shape[:2])<640 or shape and shape!=img.shape:break
                shape=img.shape
                boxes.append(detect(net,img))
                if len(boxes)==1 and len(frames)==3 and len(boxes[0])<3:break
            if len(boxes)==len(frames):
                result['row_sizes']=[len(row) for row in rows(stationary(boxes))]
            else:result['incomplete']=True
        yield result

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('model',type=Path)
    cli.add_argument('folders',type=Path,nargs='+')
    args=cli.parse_args()
    for result in screen(args.model,merge(args.folders)):print(json.dumps(result),flush=True)
