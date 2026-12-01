import json, re, subprocess, numpy as np, soundfile as sf, os
segs = json.load(open('segs.json'))
TRIM = {('4',1):74.0, ('4',15):593.0, ('5',1):70.0, ('5',20):850.0, ('6',1):65.0, ('6',9):378.0, ('6',29):1250.5}
GROUPS = {'4': [[20,21],[22,23],[24,25],[26,27],[28,29],[30,31,32]],
          '5': [[11,12],[13,14],[15,16],[17,18,19],[20,21],[22,23],[24,25,26],[27,28,29],[30,31,32],[33,34,35]],
          '6': [[9,10,11],[12,13,14],[15,16,17],[18,19,20,21],[22,23,24,25],[26,27,28],[29,30,31,32],[33,34,35,36],[37,38,39,40]]}
N = {'4':32,'5':35,'6':40}
for l in '456':
    y, sr = sf.read(f'audio/L{l}.mp3' if False else f'audio/L{l}.wav', dtype='float32')
    r = subprocess.run(['ffmpeg','-hide_banner','-i',f'audio/L{l}.wav','-af','silencedetect=noise=-38dB:d=0.25','-f','null','-'],capture_output=True,text=True).stderr
    ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r)]
    def start(n):
        a = segs[l][n-1][0]
        if (l,n) in TRIM:
            tgt = TRIM[(l,n)]; c = [e for e in ends if e <= tgt + 0.6]
            a = (max(c) if c else tgt) - 0.15
        return a
    def piece(n): a, b = start(n), segs[l][n-1][1]; return y[int(a*sr):int((b+0.3)*sr)]
    out = f'/home/claude/hsk-camp/audio/o{l}'; os.makedirs(out, exist_ok=True)
    ing = {n for g in GROUPS[l] for n in g}
    clips = {f'L{n}': piece(n) for n in range(1, N[l]+1) if n not in ing}
    gap = np.zeros(int(sr*3), dtype=np.float32)
    for g in GROUPS[l]:
        parts = []
        for n in g: parts += [piece(n), gap]
        clips[f'L{g[0]}'] = np.concatenate(parts[:-1])
    for k, w in clips.items():
        tmp = f'/tmp/{l}{k}.wav'; sf.write(tmp, w, sr)
        subprocess.run(['ffmpeg','-loglevel','error','-y','-i',tmp,'-ac','1','-ar','24000','-b:a','48k',f'{out}/{k}.mp3'],check=True); os.remove(tmp)
    print(l, len(clips), 'clips', sum(len(w) for w in clips.values())/sr/60, 'min')
