"""Automatic *proposal* of image-space parking rows from authorized timed frames.

The detector and exported CNN must independently agree across distinct,
stationary observations. Output is a local review manifest, not a published
camera profile, a legal parking bay, a vacant space, or a geographic coordinate.
"""
from pathlib import Path
from datetime import datetime
from itertools import combinations
from hashlib import sha256
import argparse,base64,json
import cv2 as cv
import numpy as np
from discover import SHA,detect,stationary,rows

WEIGHTS=Path(__file__).resolve().parents[1]/'apps/web/public/row-v1.json'

def cnn(model):
    layers=[]
    chans=1
    for layer in model['layers']:
        biases=np.asarray(layer['b'],dtype=np.float32)
        w=np.frombuffer(base64.b64decode(layer['w']),dtype=np.int8).astype(np.float32)
        weights=w.reshape(len(biases),chans,3,3)*np.asarray(layer['s'],dtype=np.float32)[:,None,None,None]
        layers.append((weights,biases));chans=len(biases)
    final=np.asarray(model['w'][1],np.float32)-np.asarray(model['w'][0],np.float32)
    delta=float(model['b'][1]-model['b'][0])
    def score(pixels):
        a=np.asarray(pixels,dtype=np.float32).reshape(1,40,40)
        a=(a-a.mean())/max(float(a.std(ddof=1)),10.)
        for weights,bias in layers:
            out=np.stack([sum(cv.filter2D(a[i],-1,w,borderType=cv.BORDER_CONSTANT) for i,w in enumerate(kernel))+b
                          for kernel,b in zip(weights,bias)])
            n=out.shape[-1]//2
            out=out[:,:n*2,:n*2].reshape(len(bias),n,2,n,2)
            a=np.maximum(out.max(axis=(2,4)),0)
        logit=delta+float(a.mean(axis=(1,2))@final)
        return float(1/(1+np.exp(-np.clip(logit,-80,80))))
    return score

def gray(frame):
    return cv.cvtColor(frame,cv.COLOR_BGR2GRAY).astype(np.float32)

def signature(frame):
    a=cv.resize(gray(frame),(200,120),interpolation=cv.INTER_AREA)
    return a.reshape(3,40,5,40).mean(axis=(1,3)).reshape(-1)

def scene(frame):
    # Exclude a frame boundary where clocks/logos typically sit. A changing
    # clock alone must not count as independently changing scene evidence.
    g=gray(frame);h,w=g.shape
    return cv.resize(g[round(h*.06):round(h*.94),round(w*.06):round(w*.94)],(256,144),interpolation=cv.INTER_AREA)

def checked_frames(frames,times):
    if len(frames)<3 or len(frames)!=len(times):raise ValueError('Three or more independently timed frames required')
    if len(frames)>8:raise ValueError('Maximum eight frames per review batch')
    if any(t.tzinfo is None for t in times):raise ValueError('Capture times require timezone')
    if any((b-a).total_seconds()<45 for a,b in zip(times,times[1:])):raise ValueError('Need at least 45 seconds between captures')
    if any(f is None or f.ndim!=3 or f.shape!=frames[0].shape or min(f.shape[:2])<640 for f in frames):raise ValueError('Missing, small or changed frame')
    signatures=[signature(f) for f in frames]
    for a,b in combinations(signatures,2):
        if min(a.std(),b.std())<4 or np.corrcoef(a,b)[0,1]<.78:raise ValueError('Viewpoint is unstable or insufficiently textured')
    scenes=[scene(f) for f in frames]
    for a,b in combinations(scenes,2):
        if float(np.abs(a-b).mean())<.35:raise ValueError('Duplicate or near-identical scene')
    return signatures

def candidate_rows(detections,frames,score,minimum=.95,min_edge=5.):
    result=[]
    h,w=frames[0].shape[:2]
    for row in rows(stationary(detections)):
        accepted=[]
        for x,y,bw,bh in row:
            x,y,bw,bh=map(int,(x,y,bw,bh))
            l=x-bw//2;t=y-bh//2
            if min(l,t)<0 or l+bw>w or t+bh>h:continue
            scores=[];edges=[]
            for frame in frames:
                patch=cv.resize(gray(frame[t:t+bh,l:l+bw]),(40,40),interpolation=cv.INTER_LINEAR)
                scores.append(score(patch));edges.append(float(np.abs(patch[2:]-patch[:-2]).mean()))
            if min(scores)>=minimum and min(edges)>=min_edge:
                accepted.append({'box':[x,y,bw,bh], 'minimum_cnn_score':round(min(scores),5),
                                 'minimum_edge':round(min(edges),3),'designated':False})
        if len(accepted)>=3:result.append(accepted)
    return result

def propose(frames,times,detect_frame,score):
    signatures=checked_frames(frames,times)
    detections=[detect_frame(f) for f in frames]
    proposed=candidate_rows(detections,frames,score)
    return {'status':'image-row-review-required','capture_times':[t.isoformat() for t in times],
            'frame_size':[frames[0].shape[1],frames[0].shape[0]],'distinct_frames':len(frames),
            'alignment':np.rint(np.median(signatures,axis=0)).astype(int).tolist(),
            'detected_vehicle_counts':[len(d) for d in detections],
            'proposed_rows':proposed,'positions':sum(map(len,proposed)),
            'geo_status':'unregistered','availability':'unknown'}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('model',type=Path)
    p.add_argument('manifest',type=Path,help='Private JSON list of {frame,capture_time}; verified source times, not file/receipt times')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    repo=Path(__file__).resolve().parents[1]
    if a.out.resolve().is_relative_to(repo):p.error('Keep review proposals outside repo until manually reviewed')
    if sha256(a.model.read_bytes()).hexdigest()!=SHA:p.error('Expected official YOLOX-S model hash')
    items=json.loads(a.manifest.read_text())
    if not isinstance(items,list):p.error('Expected list')
    frames=[cv.imread(str((a.manifest.parent/x['frame']).resolve())) for x in items]
    times=[datetime.fromisoformat(x['capture_time'].replace('Z','+00:00')) for x in items]
    cv.setNumThreads(2)
    net=cv.dnn.readNet(str(a.model))
    result=propose(frames,times,lambda f:detect(net,f),cnn(json.loads(WEIGHTS.read_text())))
    a.out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
