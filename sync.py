"""Run in a fresh film directory. Python 3.9+ with ffmpeg and ffprobe on PATH."""

import array, hashlib, json, math, struct, subprocess, sys, wave

from pathlib import Path


def check(ok, msg):

    if not ok:

        raise SystemExit(msg)


def read(name):

    return json.loads(Path(name).read_text(encoding='utf-8-sig'))


def write(name, x):

    Path(name).write_text(json.dumps(x, indent=2, ensure_ascii=False), encoding='utf-8')


def run(*args):

    return subprocess.check_output([str(v) for v in args])


def tag(name):

    return hashlib.sha256(Path(name).read_bytes()).hexdigest()[:20]


def scan(src):

    check(Path(src).resolve() != Path('voice.wav').resolve(), 'Use a separate source file.')

    run('ffmpeg','-v','error','-y','-i',src,'-map','0:a:0','-vn','-ar',48000,

        '-ac','2','-c:a','pcm_s16le','voice.wav')

    db = []

    with wave.open('voice.wav','rb') as w:

        dur = w.getnframes()/w.getframerate()

        while True:

            a = array.array('h',w.readframes(960))

            if not a:

                break

            if sys.byteorder == 'big':

                a.byteswap()

            db.append(round(10*math.log10(1e-12+sum(x*x for x in a)/len(a)/32768**2),1))

    check(dur > 0 and max(db) > -75, 'No usable sound. Check the input track.')

    q = sorted(db)

    gate = min(q[int(len(q)*.90)]-12, max(-55,q[len(q)//10]+8))

    live = [k for k,v in enumerate(db) if v>gate]

    check(live,'No active audio.')

    gaps = [[round((a+1)*.02,3),round(b*.02,3)] for a,b in zip(live,live[1:]) if b-a>=9]

    info = dict(seconds=dur,voice=tag('voice.wav'),first=live[0]*.02,last=min(dur,(live[-1]+1)*.02),quiet=gaps)

    write('audio.json',info)

    write('levels.json',dict(step=.02,dBFS=db))

    print(json.dumps(info))


def words(src):

    """Import measured timestamps in seconds from ASR or character alignment."""

    a = read('audio.json')

    check(a['voice']==tag('voice.wav'),'Rescan the recording.')

    doc = read(src)

    if isinstance(doc,list):

        raw = doc

    elif 'segments' in doc:

        raw = [w for seg in doc['segments'] for w in seg.get('words',[])]

    elif 'words' in doc:

        raw = doc['words']

    else:

        d = doc.get('alignment') or doc.get('normalized_alignment') or doc

        ch,ts,te = (d[k] for k in ('characters','character_start_times_seconds','character_end_times_seconds'))

        check(len(ch)==len(ts)==len(te),'Unmatched character timestamps.')

        raw = []

        buf = ''

        for c,l,r in list(zip(ch,ts,te))+[(' ',None,None)]:

            if c.isspace():

                if buf:

                    raw.append(dict(start=begin,end=last,word=buf))

                buf = ''

            else:

                if not buf:

                    begin = l

                buf += c

                last = r

    out = []

    for w in raw:

        start,end = float(w['start']),min(float(w['end']),a['seconds'])

        text = w.get('word',w.get('text','')).strip()

        if not text:

            continue

        check(0<=start<=end and (not out or start>=out[-1][0]),f'Check timestamps near {text}.')

        out.append([start,end,text])

    check(out,'Word timestamps missing. Use audio review.')

    write('words.json',out)

    print(f'{len(out)} timed words. Check timing, numbers and spelling before making captions.')


def stamp(t):

    n = round(t*100)

    return f'{n//360000}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}'


def plan():

    a,d = read('audio.json'), read('edit.json')

    check(a['voice']==tag('voice.wav'),'Rescan the voiceover.')

    secs = a['seconds']

    f,w,h = d.get('fps',30),d.get('width',1080),d.get('height',1920)

    check(all(isinstance(v,int) and v>0 for v in (w,h,f)) and w%2==h%2==0,'Check output size and fps.')

    n = math.ceil(secs*f-1e-8)

    shots = d['shots']

    style = d['style']

    check(style in ('process','simulation','product') and shots and shots[0]['start']==0,'Check style or opening shot.')

    for i,s in enumerate(shots):

        start = s['start']

        stop = shots[i+1]['start'] if i+1<len(shots) else secs

        check(0<=start<=s['hit']<stop<=secs and s['action'].strip() and s['phrase'].strip(),f'Bad shot {i}')

        lo = round(start*f)

        hi = round(stop*f) if i+1<len(shots) else n

        check(hi-lo>=2, f'Shot {i} is too short.')

        key = min(hi-1,max(lo,round(s['hit']*f)))

        s.update(index=i,lo=lo,hi=hi,key=key,u=(key-lo)/(hi-lo-1),frames=hi-lo)

    caps = d.get('captions',[])

    end = 0

    size = round(min(h*.039,w*.073))

    edge = round(w*.0045,1)

    margin = round(w*.12)

    title = f"""[Script Info]

ScriptType: v4.00+

PlayResX: {w}

PlayResY: {h}

ScaledBorderAndShadow: yes

WrapStyle: 0

[V4+ Styles]

Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding

Style: VO,{d.get('font','DejaVu Sans')},{size},&H00FFFFFF,&H00FFFFFF,&H00141014,&H70000000,-1,0,0,0,100,100,0,0,1,{edge},{edge/2},2,{margin},{margin},{round(h*.225)},1

[Events]

Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text

"""

    for row in caps:

        t,b,txt = row[:3]

        check(end<=t<b<=secs+.001 and b-t>=.02 and txt.strip(),'Check caption order, range or content.')

        check(not any(ch in txt for ch in '{}\\\r\n'),'Use plain captions.')

        if len(row)>3 and row[3]:

            word = row[3]

            check(word in txt,f'Missing accent {word}')

            txt = txt.replace(word,r'{\c&H47C7FF&\fscx113\fscy113}'+word+r'{\r}',1)

        title += f'Dialogue: 0,{stamp(t)},{stamp(b)},VO,,0,0,0,,{txt}\n'

        end = b

    Path('text.ass').write_text(title,encoding='utf-8-sig')

    timeline = dict(style=style,width=w,height=h,fps=f,count=n,seconds=secs,voice=a['voice'],

                    edit=tag('edit.json'),shots=shots,captions=bool(caps))

    write('timeline.json',timeline)

    print(f'{len(shots)} shots | {n} frames | {secs:.4f} seconds | {w}x{h}')


def finish(mix='voice.wav'):

    t = read('timeline.json')

    n,f,w,h,secs = (t[k] for k in ('count','fps','width','height','seconds'))

    check(tag('voice.wav')==t['voice'] and tag('edit.json')==t['edit'],'Inputs changed. Replan and rerender.')

    if mix!='voice.wav':

        with wave.open(mix,'rb') as m:

            check(abs(m.getnframes()/m.getframerate()-secs)<.001,'Mix must preserve the recording length.')

    for i in range(n):

        p = Path(f'frames/{i:06}.png')

        check(p.is_file(),f'Missing frame {i}')

        with p.open('rb') as src:

            head = src.read(24)

        check(len(head)==24 and head[:4]==b'\x89PNG' and struct.unpack('>II',head[16:24])==(w,h),f'Bad size or file for frame {i}')

    filters = ['hqdn3d=3:2:2:2'] if read('edit.json').get('denoise') else []

    if t['captions']:

        filters.append('ass=text.ass')

    vf = ['-vf',','.join(filters)] if filters else []

    run('ffmpeg','-v','error','-xerror','-y','-framerate',f,'-start_number',0,'-i','frames/%06d.png',

        '-i',mix,'-map','0:v:0','-map','1:a:0',*vf,'-t',f'{n/f:.8f}','-c:v','libx264','-crf',17,

        '-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar',48000,'-movflags','+faststart','check.mp4')

    streams = json.loads(run('ffprobe','-v','error','-of','json','-show_streams','check.mp4'))['streams']

    v,a = [next(s for s in streams if s['codec_type']==kind) for kind in ('video','audio')]

    check(int(v['nb_frames'])==n and abs(float(v['duration'])-secs)<=1/f+.001

          and abs(float(a['duration'])-secs)<=.024 and abs(float(a.get('start_time',0)))<=.024,

          'Duration or audio start mismatch. Inspect check.mp4.')

    run('ffmpeg','-v','error','-xerror','-i','check.mp4','-f','null','-')

    Path('check.mp4').replace('final.mp4')

    print(f"Verified final.mp4 | {n} frames | video {v['duration']}s | audio {a['duration']}s")


if __name__ == '__main__':

    op,*args = sys.argv[1:]

    {'scan':scan,'words':words,'plan':plan,'finish':finish}[op](*args)
