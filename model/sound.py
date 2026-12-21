"""Original, quiet winter ambience and one-shots, no external samples."""
import math, random, wave, array
from math import tau, sin, exp
from pathlib import Path
R=22050
root=Path(__file__).resolve().parents[1]/'game'
random.seed(520)
def save(name,values):
    k=28600/max(map(abs,values))
    with wave.open(str(root/(name+'.wav')),'wb') as out:
        out.setparams((1,2,R,len(values),'NONE',''))
        out.writeframes(array.array('h',(int(x*k) for x in values)).tobytes())
def rand():return random.uniform(-1,1)
def noise(sec,speed):
    x=0
    for i in range(round(R*sec)):
        x+=speed*(rand()-x)
        yield x
def bell(t):
    return sum(sin(tau*t*f)*a*exp(-t*d) for f,a,d in [(784,1,3),(1569,.49,4),(2146,.135,9),(3138,.06,13),(779,.426,4)])*min(1,t*250)
save('bell',[bell(i/R)+.55*bell(max(0,i/R-.117)*1.2599) for i in range(2*R)])

def swell(t, start, peak, end):
    """Smooth, silent endpoints for heel contact and the toe brushing forward."""
    if not start < t < end:
        return 0.0
    u = (t-start)/(peak-start) if t < peak else (end-t)/(end-peak)
    return sin(tau*u/4)**2

def footstep(snow):
    # Filtered friction with a separate, softer layer for weight on the sole.
    samples = []
    brush = sole = low = 0.0
    for i, n in enumerate(noise(.43, .32 if snow else .19)):
        t = i/R
        brush += (.38 if snow else .24)*(n-brush)
        sole += .094*(brush-sole)
        low += .055*(sole-low)
        weight = (sole-low)*swell(t, 0, .056, .181)
        scuff = (brush-sole)*(.63*swell(t, .008, .071, .158)
                              + swell(t, .071, .139, .318))
        if snow:
            samples.append(.86*weight + .59*scuff*(1+.14*sin(143*t)))
        else:
            wood = .028*sin(tau*211*t) + .013*sin(tau*324*t)
            samples.append(weight + wood*swell(t, .006, .048, .16) + .27*scuff)
    return samples

save('snow', footstep(True))
save('floor', footstep(False))
for name in ['wind','embers']:
    A=[]
    hp=0
    for i,n in enumerate(noise(14,.038)):
        t=i/R
        hp+=.008*(n-hp)
        x=(n-hp)*(.67+.17*sin(t*1.346)+.12*sin(t*2.694))
        if name=='embers':x+=.041*rand()
        A.append(x)
    if name=='embers':
        for j in range(183):
            i=random.randrange(len(A)-2000)
            a=random.uniform(.15,1.45)
            for k in range(1800):A[i+k]+=a*rand()*exp(-k/102)
    save(name,A)
