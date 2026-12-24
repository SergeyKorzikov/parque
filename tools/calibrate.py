"""Project surveyed bay ground points only after independent validation."""
import json
import sys
import cv2 as cv
import numpy as np


def calibrate(data):
    # Every control is [u, v, longitude, latitude] on the same road plane.
    control = np.asarray(data['control'],float)
    checks = np.asarray(data['checks'],float)
    if len(control)<4 or len(checks)<2:
        raise ValueError('Four controls and two independent checks required')
    survey = np.vstack([control,checks])
    if not np.isfinite(survey).all() or len(np.unique(survey[:,:2],axis=0))!=len(survey):
        raise ValueError('Invalid or repeated survey points')
    base = control[0,2:]
    meters = np.array([111320*np.cos(np.deg2rad(base[1])),111320])
    hull = cv.convexHull(control[:,:2].astype('float32'))
    matrix,_ = cv.findHomography(control[:,:2],(control[:,2:]-base)*meters,0)
    if matrix is None or cv.contourArea(hull)<100:
        raise ValueError('Degenerate calibration')

    def project(uv):
        if cv.pointPolygonTest(hull,tuple(map(float,uv)),False)<0:
            raise ValueError('Outside control hull')
        p = matrix@np.array([*uv,1])
        if not np.isfinite(p).all() or abs(p[2])<1e-8:
            raise ValueError('Unstable projection')
        return p[:2]/p[2]

    errors = [np.linalg.norm(project(p[:2])-(p[2:]-base)*meters) for p in survey]
    if max(errors)>.75:
        raise ValueError('Ground check error exceeds 75 cm')
    slots = []
    for bay in data['bays']:
        if bay['designated'] is not True:
            raise ValueError('Bay not verified')
        point = project(bay['ground'])
        if any(np.linalg.norm(point-(np.array(s['point'])-base)*meters)<1.8 for s in slots):
            raise ValueError('Overlapping positions')
        ref = bay['emptyReference']
        if len(ref)!=100 or not np.isfinite(ref).all() or np.std(ref)<3:
            raise ValueError('Invalid empty reference')
        slots.append(dict(point=(base+point/meters).tolist(),designated=True,emptyReference=ref))
    return slots


if __name__=='__main__':
    print(json.dumps(calibrate(json.load(sys.stdin))))
