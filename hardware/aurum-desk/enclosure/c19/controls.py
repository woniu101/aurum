"""Check cap/stem coupled movement and RT1 routing in the C1.9 assembly."""
from motion import *
from itertools import combinations
def check(kind):
    groups={}
    for line in (temp/'mesh19'/(kind+'.jsonl')).read_text().splitlines():
        n,p,t=json.loads(line)
        groups[n]=trimesh.Trimesh(np.reshape(p,(-1,3)),np.reshape(t,(-1,3)),process=False)
    def find(k):
        g=[v for n,v in groups.items() if n.startswith(k)]
        assert len(g)==1,k
        return g[0]
    managers={}
    def gap(ax,bx,off=(0,0,0)):
        if ax not in managers:
            managers[ax]=CollisionManager()
            managers[ax].add_object('fixed',find(ax))
        return managers[ax].min_distance_single(find(bx),transform=translation_matrix(off))
    print(kind)
    for cap,stem in [('23 ','Stem0'),('24 ','Stem1')]:
        rest=gap(stem,cap)
        # Distinguish diagonal clearance at the guide lip from travel to a PCB stop.
        lo,hi=0.,1.
        for _ in range(15):
            mid=(lo+hi)/2
            if gap('EDA Board',cap,[0,0,-mid])>.00001:lo=mid
            else:hi=mid
        stop=lo
        print('PCB initial / fully pressed nearest',gap('EDA Board',cap),gap('EDA Board',cap,[0,0,-.55]))
        print(cap,'rest, travel to PCB stop, after 0.55',round(rest,4),round(stop,4),round(stop-.55,4))
        assert abs(rest-.30)<.002 and stop>.742
        # Relative travel to first contact, then both descend together.
        for dx in [-.3,0,.3]:
            for dy in [-.3,0,.3]:
                for t in np.linspace(0,.55,56):
                    # Back off the intended face contact by 1 micrometre to test for binding.
                    d=gap(stem,cap,[dx,dy,-min(t,.299)])
                    assert d>.0009,(cap,t,dx,dy,d)
                assert abs(gap(stem,cap,[dx,dy,-.30]))<.002
        assert gap(stem,cap,[.46,0,0])<=0
        print('lateral limit at rest',gap(stem,cap,[.4,0,0]),'mm gap at +0.40 shift')
    # Direction reversal: first free play, then the lever follows by 1.70 mm.
    print('fork to lever, body and board at rest',*[round(gap(k,'28 '),4) for k in ('Slider','SW4 MSK','EDA Board')])
    assert abs(gap('Slider','28 ')-.40)<.002
    for dx in (-.401,.401):assert gap('Slider','28 ',[dx,0,0])<=0
    for sign in [-1,1]:
        for t in np.linspace(0,2.5,101):
            rel=sign*(min(t,.80)-.40)
            assert gap('Slider','28 ',[np.clip(rel,-.399,.399),0,0])>.0009
            offset=[sign*(t-1.25)-.85,0,-.01]
            for n in ['02 ','SW4 MSK','EDA Board','23 ']:
                assert gap(n,'28 ',offset)>0,(sign,t,n)
    print('fork full stroke nominal 2.50 (0.80 free + 1.70 engaged), reversal passes')
    rt=[n for n in groups if n.startswith('10 RT1')]
    assert len(rt)==6
    other=CollisionManager()
    for n,g in groups.items():
        if n not in rt and not n.startswith(('EDA Board','09 ')):other.add_object(n,g)
    for n in rt:
        g=groups[n]
        near,who=other.min_distance_single(g,return_name=True)
        pcb=gap('EDA Board',n)
        bat=gap('09 ',n)
        print(n,'board, battery, nearest other (mm)',round(pcb,4),round(bat,4),round(near,4),who)
        assert near>0 and min(pcb,bat)>=-1e-5
    contacts=set()
    for a,b in combinations(rt,2):
        if gap(a,b)<1e-5:contacts.add((a,b))
    assert len(contacts)==5,contacts
    for i in (1,2):
        lead=f'10 RT1 insulated lead {i}'
        assert abs(gap(lead,f'10 RT1 joint {i}'))<.001 and abs(gap(lead,'10 RT1 MF55'))<.001
    print('RT1 pair separation',round(gap('10 RT1 insulated lead 1','10 RT1 insulated lead 2'),3))
for kind in sys.argv[1:] or ('Rear','Side'):check(kind)
