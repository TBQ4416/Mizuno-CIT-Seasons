"""The End of the World (Arthur Kent / Sylvia Dee) · 暮潮听音室.
An instrumental orchestration for the gallery. No vocal, master recording or MIDI input.
Rebuild with python nocturne.py from work/atrium. Samples are cached under build/.
"""
from common import D, WORK, save, sha
from ensemble import Orchestra, prepare, sf, np, R

TRACK=D/'score/sounds/music/seasons/coda.ogg'
# Each voicing is written from double bass to first violins, relative to Bb3.
CHORDS={
 'I':(-24,-12,-5,4,7,14), 'Ia':(-20,-8,0,7,12,16),
 'VI':(-15,-8,0,4,7,12), 'III':(-20,-8,-1,4,7,14),
 'IV':(-19,-7,0,5,9,16), 'iv':(-19,-7,0,5,8,14),
 'ii':(-22,-10,-3,0,5,12), 'ii6':(-19,-7,2,5,9,12),
 'V':(-17,-5,2,7,11,14), 'Vs':(-17,-5,2,5,12,14),
 'Va':(-25,-5,2,7,11,14), 'V7':(-17,-5,-1,5,7,14),
 'G':(-15,-8,1,4,7,16), 'I6':(-24,-12,-5,4,9,12),
 'I7':(-24,-5,-2,4,7,12), 'II':(-22,-10,-3,0,6,12),
 'L':(-16,-4,3,6,12,15), 'T':(-18,-6,1,6,10,13),
}
# Two pulses per symbol. Quiet opening, two statements, middle eight, reprise,
# a chromatic lift into the last statement and four bars to let the room breathe.
VERSE='I I Vs V VI VI III III IV ii III G'
PARTS=[
 'I I6 Ia Ia IV iv Vs V',
 VERSE+' ii ii iv V',
 VERSE+' ii V I I7',
 'IV IV I Ia ii V I I III III G G ii ii iv V7',
 VERSE+' ii V I T',
 'I Ia Vs V VI VI III III IV ii III G ii V I I',
 'IV iv I Ia ii Vs I I6',
]
BPM=[[57,58,60,56],[60,61,61,59,61,61,59,55],[62,63,62,61,64,63,60,58],
     [63,64,64,61,65,63,60,54],[62,63,63,63,64,63,59,54],[59,60,61,60,62,61,58,52],[56,55,51,45]]
# Scale degree and position within a two-bar phrase, measured in triplets.
# The main line changes players at breaths, with answers in the unoccupied bars.
A=[(0,3),(3,3),(5,2),(6,1),(9,3),(11,6),(12,5),(15,2),(21,None)]
B=[(0,1),(3,1),(5,0),(6,-1),(9,1),(11,4),(12,3),(20,None)]
C=[(-1,2),(0,6),(3,6),(5,5),(6,6),(9,7),(12,5),(14,3),(15,5),(19,None)]
D1=[(-2,3),(0,6),(3,5),(6,4),(9,3),(11,2),(12,3),(15,4),(21,None)]
D2=[(-2,3),(0,6),(3,4),(5,2),(6,1),(9,0),(11,2),(12,1),(21,None)]
BRIDGE=[
 [(-1,1),(0,-1),(2,-1),(3,1),(5,1),(6,4),(8,4),(9,6),(11,6),(12,5),(15,3),(20,None)],
 [(0,1),(2,0),(3,0),(5,2),(6,2),(8,4),(9,6),(11,6),(12,5),(19,None)],
 [(-1,6),(0,7),(3,5),(5,3),(6,5),(10,None),(11,5),(12,6),(14,7),(15,5),(17,3),(18,5),(21,None)],
 D1]
def tone(n):
    octv,degree=divmod(n-1,7)
    return 12*octv+(0,2,4,5,7,9,11)[degree]
def arrange():
    pulses=[b for section in BPM for b in section]
    ticks=[]
    for i,bpm in enumerate(pulses):
        for j in range(12):
            rit=(1+.028*(j-8)) if j>=9 and i in (3,11,19,27,35,43,47) else 1
            ticks.append(20/bpm*rit*(1.014,.995,.991)[j%3])
    t=.54+np.cumsum([0]+ticks)
    o=Orchestra(t)
    def line(at,phrase,inst,octave,gain,tonic,delay=0,lead=True):
        for i,((start,deg),(end,_)) in enumerate(zip(phrase,phrase[1:])):
            if deg is None:continue
            length=(end-start)/3
            connected=bool(i and phrase[i-1][1] is not None)
            vel=gain*(.8 if length<.6 else 1.03 if length>1.3 else 1)
            if start in [0,6,12]:vel*=1.055
            o.note(inst,tonic+tone(deg)+octave,at+start/3+delay,length-(.029 if length<1 else .063),
                   vel,lead=lead,legato=connected)
    # Marks are beats, offset from the beginning of each part.
    # The last reprise goes up one semitone, as in the classic recording.
    start=0
    for page,part in enumerate(PARTS):
        chords=part.split()
        assert len(chords)==2*len(BPM[page])
        tonic=58+int(page>=5)
        volume=[.61,.68,.85,1.06,1.1,1.26,.66][page]
        def play(inst,offset,b,d,v,pan=None):
            o.note(inst,tonic+offset,start+b,d,v*volume,pan)
        for j,k in enumerate(chords):
            b=j*2
            bass,vc,va,v2,v1,top=CHORDS[k]
            mass=.91+.15*np.sin(j*np.pi/len(chords))
            if page==0:mass*=.55+.055*j
            if page==6:mass*=1-.075*j
            same=j>0 and chords[j-1]==k
            ahead=j+1<len(chords) and chords[j+1]==k
            if not same:
                hold=3.84 if ahead else 1.91
                play('cello',vc,b,hold,.213*mass)
                if page or j>=4:play('bass',bass,b,hold*.91,.141*mass)
                play('viola',va,b+.04,hold-.04,.138*mass)
                play('violin',v2,b+.036,hold,.126*mass,-.24)
                if page>=2 or j>=8:
                    play('violin',v1,b+.05,hold-.08,.113*mass)
                if page in (3,4,5) and (j>=6 or page==5):
                    play('horn',vc+12,b+.11,hold-.12,.155*mass)
                    play('violin',top,b+.135,hold-.08,.097*mass,-.56)
                if page==6 or page==0 or (page==1 and j%4==0):
                    play('felt',vc-12,b,2.5,.32)
                    for v,u in enumerate([va,v2,v1]):play('felt',u,b+.037*v,2.1,.135)
            if page in (0,1,2,6) or j>=8 or page==5:
                chord=[vc,va,v2,v1,top]
                motif=[0,1,2,3,2,1] if not j%2 else [0,2,3,4,3,2]
                if page==3:motif=[0,1,2,1,3,4]
                for h,u in enumerate(motif):
                    if page in (0,1,6) and h in [1,4]:continue
                    if page==6 and j>=6:continue
                    play('harp',chord[u],b+h/3,1.47,.134*mass*(1.24 if h==0 else 1))
            if page in (3,4,5) and not(page==4 and j<6):
                for h,u in enumerate([va,v2,v1,va,v1,v2]):
                    play('viola',u,b+h/3,.225,(.076 if h%3 else .101)*mass,-.03)
                if not j%2:play('horn',va,b,1.85,.103*mass,.21)
            if page in (2,4,5) and j in (0,4,8,12):
                for h,q in enumerate([vc,va,v2,v1,top,va+24]):
                    play('harp',q,b-.49+.085*h,.97,.113)
        if page in (0,6):
            for b,d in [(0,5),(2,9),(3,8),(4,7),(7,3),(8,4),(10,6),(11,5),(12,3 if page==0 else 1)]:
                play('celesta',tone(d)+12,b,1.7,.086 if b%2 else .132)
            notes=[(0,5),(6,9),(9,8),(12,7),(18,3),(23,None)] if not page else [(0,6),(6,4),(12,3),(18,2),(21,None)]
            line(start,notes,'solo_violin' if not page else 'clarinet',0,.192,tonic,lead=False)
            if page:
                line(start+8,[(0,2),(6,5),(12,1),(23,None)],'flute',12,.135,tonic,lead=False)
                play('felt',0,12,3.73,.39)
                play('harp',12,12.05,3.5,.26)
        else:
            phrases=BRIDGE if page==3 else [A,B,C,D1 if page==1 else D2]
            solo={1:['oboe','clarinet','oboe','clarinet'],2:['solo_violin']*4,
                  3:['flute','flute','oboe','solo_violin'],4:['cello','cello','violin','violin'],
                  5:['violin','violin','violin','solo_violin']}[page]
            for q,melody in enumerate(phrases):
                when=start+q*8
                inst=solo[q]
                high=12 if inst=='flute' or page in (2,5) or (page==4 and q>=2) else 0
                line(when,melody,inst,high,[0,.48,.52,.53,.6,.67][page],tonic)
                if page==5 or (page==4 and q>=2) or (page==3 and q<2):
                    line(when,melody,'flute' if page==5 and q<3 else 'clarinet',
                         12 if page==5 and q<3 else 0,.257,tonic,.016,False)
                if page==5:
                    line(when,melody,'cello' if q<3 else 'oboe',0,.36,tonic,.028,False)
                if q<2 and page!=3:
                    answer=([(0,2),(2,3),(3,5),(5,4),(6,3),(10,None)] if not q
                            else [(0,5),(2,3),(3,2),(5,1),(6,2),(9,None)])
                    line(when+6,answer,'flute' if page in (1,4) else 'clarinet',
                         12 if page in (1,4) else 0,.123*volume,tonic,.035,False)
            if page in (2,3,5):
                for j in (3,7,11,15):
                    chord=CHORDS[chords[j]]
                    play('celesta',chord[4]+12,j*2+.66,1.23,.071)
            if page==4:
                play('horn',6,30,1.96,.2)
                play('bass',-18,30,1.93,.18)
        start+=2*len(chords)
    return o

if __name__=='__main__':
    prepare()
    orchestra=arrange()
    print('notes',len(orchestra.score),'length',round(orchestra.time[-1],2),flush=True)
    mix=orchestra.render()
    target=WORK/'coda.ogg'
    import imageio_ffmpeg, subprocess
    assert np.isfinite(mix).all()
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-f','f32le','-ar',str(R),
                    '-ac','2','-i','pipe:0','-metadata','title=The End of the World (暮潮听音室)',
                    '-metadata','composer=Arthur Kent','-metadata','album=水野四季馆 · 花时漫游',
                    '-codec:a','libvorbis','-q:a','5',str(target)],input=mix.astype('<f4').tobytes(),
                   check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    a,rate=sf.read(target,dtype='float32')
    peak=float(np.max(abs(a)))
    rms=float(np.sqrt(np.mean(a**2)))
    assert 150<len(a)/R<230 and rate==R and a.shape==mix.shape and peak<.95 and .085<rms<.135
    assert not np.any(~np.isfinite(a)) and a.shape[1]==2
    save(WORK/'coda_notes.json',orchestra.score)
    print('length',len(a)/R,'peak',peak,'rms',rms,'sha256',sha(target))
    target.replace(TRACK)
