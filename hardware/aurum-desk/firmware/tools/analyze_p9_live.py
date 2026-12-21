"""Summarize the USB test trace, independently count dark sweeps in the camera crop."""
import argparse
import csv
from collections import Counter
from pathlib import Path
import re
import statistics
import subprocess


def stats(values):
    if not values:
        return None
    x=sorted(values)
    return dict(n=len(x), median=statistics.median(x), mean=round(statistics.mean(x),1),
                p95=x[(95*len(x)-1)//100], maximum=x[-1])


def parse(path,boot):
    log=path.read_text(encoding='utf-8')
    start=float(re.search(r'([\d.]+) START',log)[1])
    polls, frames, received = [], [], {}
    origin=None
    if boot:
        anchor=re.search(r'I \((\d+)\).*SNTP synced unix_ms=(\d+)',boot.read_text(encoding='utf-8'))
        if not anchor:
            raise ValueError('Expected an SNTP anchor from the same boot')
        origin=int(anchor[2])-int(anchor[1])
    observed=[]
    during=log.split(' START\n',1)[1].split(' STOP\n',1)[0]
    pending=None
    last_action=None
    presses=0
    for line in during.splitlines():
        match=re.match(r'([\d.]+) I \((\d+)\) (.+)',line)
        if not match:
            continue
        sec=round(float(match[1])-start,3)
        tick=int(match[2])
        text=match[3]
        kv=dict(re.findall(r'(\w+)=([^ ]+)',text))
        if 'p4: action=1 ' in text:
            last_action=(tick,kv['mode'])
            presses+=1
        if 'p5: sku=' in text and (not observed or observed[-1]!=kv['buy']):
            observed.append(kv['buy'])
        if 'p9: poll ' in text:
            polls.append((int(kv['start_ms']),int(kv['http_ms']),int(kv['valid'])))
            if kv['valid']=='1':
                received.setdefault(kv['source_ms'],tick)
        if 'p9: display=' in text:
            pending=(sec,tick,kv)
        if pending and ('p4: PART ' in text or 'p4: FULL ' in text or 'p4: SKIP ' in text):
            t,done,job=pending
            pending=None
            if job['display']=='SKIP':
                continue
            stamp=job['source_ms']
            latency=None
            if last_action and job['reason']=='page' and last_action[1]==kv['mode']:
                latency=done-last_action[0]
                last_action=None
            frames.append(dict(time_s=t,kind=job['display'],reason=job['reason'],live=int(job['live']),
                               page=kv['mode'],resume=int(job.get('resume',0)),page_ms=latency,
                               streak=int(job['streak']),changed=int(job['changed']),status=kv['status'],
                               buy=kv['buy'],sell=kv['sell'],source_ms=stamp,refresh_ms=int(kv['ms']),
                               source_age_ms=origin+done-int(stamp) if origin and stamp!='0' else None,
                               received_to_done_ms=done-received[stamp] if stamp in received else None,
                               result=int(kv['result'])))
    print('test seconds',round(float(log.split(' STOP\n')[0].splitlines()[-1].split()[0])-start,2))
    print('poll spacing ms',stats([b[0]-a[0] for a,b in zip(polls,polls[1:])]))
    print('request ms',stats([p[1] for p in polls]),'valid',sum(p[2] for p in polls))
    # Profile and page transitions can show an unchanged price. Compare
    # consecutive changes only, starting with the first sampled quote.
    displayed=[]
    if polls and observed:
        last=observed[0]
        for f in frames:
            if f['source_ms'] not in received or f['buy']==last:
                continue
            displayed.append(f['buy'])
            last=f['buy']
    print('buy transitions after first sample',max(0,len(observed)-1),'displayed',len(displayed),
          'match screen log',observed[1:]==displayed)
    print('wake',Counter(f['kind'] for f in frames if f['resume']))
    print('page presses',presses,'page, kind, action to done ms',
          [(f['page'],f['kind'],f['page_ms']) for f in frames if f['reason']=='page'])
    print('source age at display ms',stats([f['source_age_ms'] for f in frames if f['source_age_ms'] is not None]))
    print('pauses',during.count('automatic updates paused'),'idle',during.count('idle: panel'),
          'errors',during.count('panel error')+during.count('timeout, BUSY')+sum(f['result']!=0 for f in frames))
    print('frames',len(frames),Counter(f['reason'] for f in frames),'max streak',max((f['streak'] for f in frames),default=0))
    for kind in ('PART','FULL'):
        rows=[f for f in frames if f['kind']==kind]
        print(kind,'refresh ms',stats([f['refresh_ms'] for f in rows]))
        print(kind,'receipt to display ms',stats([f['received_to_done_ms'] for f in rows
              if f['received_to_done_ms'] is not None and f['reason'] not in ('page','profile')]))
        if origin:
            print(kind,'source age ms',stats([f['source_age_ms'] for f in rows if f['source_age_ms'] is not None]))
    print('successive changes <=2.5s',sum(b['time_s']-a['time_s']<=2.5 and a['buy']!=b['buy'] for a,b in zip(frames,frames[1:])))
    print('restored', 'bench poll=5 saved=5' in log, 'rest observed', ' STOP\n' in log and 'automatic updates paused' in log.split(' STOP\n')[-1])
    return frames


def camera(folder,frames,ongoing):
    import numpy as np
    # Calibrated to the 176 x 200 crop and the angle on this bench.
    # Keep the original polarity metric and track brightness relative to a
    # local baseline as the camera adjusts exposure and the layout changes.
    y,x=np.mgrid[:200,:176]
    dx,dy=x-90,y-99
    roi=(np.abs(.81*dx+.58*dy)<53)&(np.abs(.81*dy-.58*dx)<27)
    chunks=[]
    levels=[]
    template=None
    def read_panel(clip):
        raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(clip),'-vf',
                                     'format=gray','-f','rawvideo','-'])
        video=np.frombuffer(raw,dtype=np.uint8).reshape(-1,200,176)
        # Normalize with a strip of bare desk outside the glass. Exposure
        # changes darken the whole scene, unlike an actual panel inversion.
        background=np.median(video[:,140:184,4:32],axis=(1,2))
        pixels=video[:,roi].astype('f')
        return pixels,np.median(pixels,axis=1)/np.maximum(background,1)

    for clip in sorted(folder.glob('cam[0-9][0-9].mp4'))[:(-1 if ongoing else None)]:
        pixels,level=read_panel(clip)
        levels.append(level)
        pixels-=pixels.mean(1,keepdims=True)
        pixels/=np.maximum(1,np.linalg.norm(pixels,axis=1,keepdims=True))
        if template is None:
            template=pixels[12:48].mean(axis=0)
            template/=np.linalg.norm(template)
        chunks.append(pixels@template)
    if not chunks:
        return
    correlation=np.concatenate(chunks)
    # Group multiple black-white pulses in the same full waveform together.
    luma=np.concatenate(levels)
    # The median in a centered 6-second window represents the white paper.
    # A changing page may have no recognizable digits from the first page.
    def sweeps(level):
        baseline=np.median(np.lib.stride_tricks.sliding_window_view(
            np.pad(level,36,mode='reflect'),73),axis=1)
        dark=np.flatnonzero((level < .72*baseline) & (np.arange(len(level))>=12))/12
        groups=np.split(dark,np.flatnonzero(np.diff(dark)>1.5)+1)
        return baseline,[g[0] for g in groups if len(g)>=2]
    baseline,starts=sweeps(luma)
    full=[f['time_s'] for f in frames if f['kind']=='FULL' and f['time_s']<len(correlation)/12+1]
    print('camera frames',len(correlation),'seconds',round(len(correlation)/12,2),'dark sweeps',len(starts),'FULL',len(full))
    print('dark begins',','.join('%.2f'%x for x in starts))
    if full and len(full)==len(starts):
        offsets=np.array(full)-np.array(starts)
        print('FULL completion minus dark onset range (s)',round(float(min(offsets)),2),round(float(max(offsets)),2))
    np.savetxt(folder/'polarity.csv',np.column_stack((np.arange(len(correlation))/12,correlation,luma,baseline)),
               delimiter=',',fmt='%.3f',header='video_seconds,contrast_correlation,relative_luma,baseline',comments='')
    if not ongoing and (folder/'daily.mp4').exists():
        _,daily=read_panel(folder/'daily.mp4')
        print('daily camera frames',len(daily),'dark sweeps',len(sweeps(daily)[1]))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('--camera',action='store_true')
    ap.add_argument('--boot',type=Path,help='Optional same-boot serial log with SNTP time')
    ap.add_argument('--ongoing',action='store_true',help='exclude the open camera segment')
    args=ap.parse_args()
    frames=parse(args.folder/'trace.txt',args.boot)
    if frames:
        with (args.folder/'refresh.csv').open('w',encoding='utf-8-sig',newline='') as out:
            writer=csv.DictWriter(out,fieldnames=list(frames[0]))
            writer.writeheader()
            writer.writerows(frames)
    if args.camera:
        camera(args.folder,frames,args.ongoing)
