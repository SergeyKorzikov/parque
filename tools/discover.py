"""Discover stationary vehicle rows from local frames of a fixed view.
Run python discover.py yolox_s.onnx a.jpg b.jpg c.jpg > rows.json
Use samples from separate minutes. Review rows and ground control before use.
"""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import cv2 as cv
import numpy as np

SHA = 'c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063'
STRIDES = np.concatenate([np.full((640//s)**2,s) for s in (8,16,32)])[:,None]
GRID = np.vstack([np.stack(np.mgrid[0:640//s,0:640//s][::-1],axis=-1).reshape(-1,2) for s in (8,16,32)])


def detect(net, frame):
    height,width = frame.shape[:2]
    boxes,scores = [],[]
    for y in np.linspace(0,height-640,math.ceil(height/640*1.15),dtype=int):
        for x in np.linspace(0,width-640,math.ceil(width/640*1.15),dtype=int):
            net.setInput(cv.dnn.blobFromImage(frame[y:y+640,x:x+640]))
            pred = net.forward().reshape(-1,85)
            xy = (pred[:,:2]+GRID)*STRIDES
            wh = np.exp(pred[:,2:4])*STRIDES
            prob = pred[:,4]*pred[:,[7,9,10,12]].max(1)
            for i in np.where(prob>.22)[0]:
                boxes.append([*(xy[i]-wh[i]/2+[x,y]),*wh[i]])
                scores.append(float(prob[i]))
    return [[*boxes[i],scores[i]] for i in cv.dnn.NMSBoxes(boxes,scores,.22,.45)]


def stationary(frames):
    # Match by center and size. One detection per frame contributes to a track.
    tracks = []
    for t,boxes in enumerate(frames):
        for x,y,w,h,conf in sorted(boxes,key=lambda b:-b[-1]):
            if min(w,h)<10 or w/h<.6 or w/h>4:
                continue
            point = np.array([x+w/2,y+h/2,w,h])
            options = []
            for i,track in enumerate(tracks):
                if t in track:
                    continue
                ref = np.median(list(track.values()),axis=0)
                distance = np.linalg.norm((ref[:2]-point[:2])/ref[2:])
                if distance<.32 and np.all(np.abs(np.log(point[2:]/ref[2:]))<.62):
                    options.append((distance,i))
            if options:
                tracks[min(options)[1]][t]=point
            else:
                tracks.append({t:point})
    return np.array([np.median(list(track.values()),axis=0) for track in tracks
                     if len(track)>=max(3,math.ceil(len(frames)*.6))])


def rows(points):
    # Fit perspective rows by enumerating lines, then split at large gaps.
    result=[]
    while len(points)>=3:
        best=[]
        for a,b in itertools.combinations(points,2):
            direction=b[:2]-a[:2]
            length=np.linalg.norm(direction)
            if length<max(a[2],b[2]):continue
            axis=direction/length
            delta=points[:,:2]-a[:2]
            along=delta@axis
            across=np.abs(delta@np.array([-axis[1],axis[0]]))
            group=[]
            for i in np.argsort(along):
                if across[i]>.31*points[i,3]:continue
                if group:
                    j=group[-1]
                    step=(along[i]-along[j])/min(points[i,2],points[j,2])
                    if step<.33:continue
                    if step>2.2:group=[]
                group.append(int(i))
                if len(group)>len(best):best=group.copy()
        if len(best)<3:break
        result.append(sorted(np.rint(points[best]).astype(int).tolist()))
        points=np.delete(points,best,axis=0)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model',type=Path)
    parser.add_argument('frames',nargs='+',type=Path)
    args=parser.parse_args()
    if hashlib.sha256(args.model.read_bytes()).hexdigest()!=SHA:
        parser.error('Expected official YOLOX-S release 0.1.1rc0')
    cv.setNumThreads(2)
    net=cv.dnn.readNet(str(args.model))
    seen=set()
    detections=[]
    size=None
    for path in args.frames:
        frame=cv.imread(str(path))
        if frame is None or min(frame.shape[:2])<640:parser.error('Missing or small frame')
        if size and frame.shape!=size:parser.error('Resolution changed')
        size=frame.shape
        digest=hashlib.sha256(frame).digest()
        if digest not in seen:
            seen.add(digest)
            detections.append(detect(net,frame))
    if len(seen)<3:parser.error('Need at least three distinct frames')
    print(json.dumps(dict(size=size[:2],rows=rows(stationary(detections)))))
