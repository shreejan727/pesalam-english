"""Portrait illustration, character acting and typesetting."""
from functools import lru_cache
from pathlib import Path
import sets_art
from math import sin, cos
from PIL import Image, ImageDraw, ImageFont, features

INK, PAPER, SUN, MINT = "#17203b", "#fff8e8", "#ffcf55", "#79ebc6"
FONT = Path(__file__).parent / "fonts"


@lru_cache(maxsize=160)
def font(size, tamil=False):
    if tamil and not features.check("raqm"):
        raise RuntimeError("Install a Pillow wheel with RAQM for Tamil shaping")
    return ImageFont.truetype(str(FONT / ("NotoSansTamil-Bold.ttf" if tamil else "NotoSans-Bold.ttf")), size)


@lru_cache(maxsize=256)
def layout(text, width, height, size, tamil):
    for pt in range(size, 21, -2):
        face = font(pt, tamil)
        rows = [[]]
        for word in text.split():
            if rows[-1] and face.getlength(" ".join(rows[-1]+[word])) > width:
                rows.append([])
            rows[-1].append(word)
        step = int(pt * 1.43)
        if step * len(rows) <= height and all(face.getlength(" ".join(r)) <= width for r in rows):
            return rows, step, face
    raise ValueError("Text too long for frame: " + text)


def label(d, text, y, size, color=PAPER, height=110, width=854, active=-1, tamil=False, x=540):
    rows, step, face = layout(text, width, height, size, tamil)
    top = y - (len(rows)-1)*step/2
    index = 0
    for row in rows:
        left = x - face.getlength(" ".join(row))/2
        for word in row:
            w = face.getlength(word)
            if index == active:
                d.rounded_rectangle((left-7, top-step*.44, left+w+7, top+step*.46), 15, SUN)
            d.text((left, top), word, INK if index == active else color, face, anchor="lm")
            left += w + face.getlength(" ")
            index += 1
        top += step


@lru_cache(maxsize=6)
def room(mode):
    # Layered skyline seen through a sunlit window.
    sky, haze, far, near = [
        ("#ff9475","#ffdd9f","#e38e76","#a95b67"),
        ("#58c6c4","#ffecbb","#76adb6","#497b96"),
        ("#8276cf","#fca890","#9d72ac","#57558a")][mode]
    im = Image.new("RGB", (1080, 1920), INK)
    d = ImageDraw.Draw(im)
    from PIL import ImageColor
    for y in range(1150):
        d.line((0,y,1080,y), tuple(int(a+(b-a)*y/1150) for a,b in zip(ImageColor.getrgb(sky), ImageColor.getrgb(haze))))
    d.ellipse((700,348,968,616), "#fff0b8")
    for layer, color in enumerate([far,near]):
        for i in range(11):
            x = i*119-55*layer
            y = 710+layer*164-((i*71+mode*50)%228)
            d.rectangle((x,y,x+108,1160),color)
            for j in range(3):
                for k in range(5):
                    a,b = x+14+j*30,y+19+k*45
                    d.rectangle((a,b,a+12,b+23), haze if (i+j+k)%4==0 else sky)
    for x in (40,520,1020):
        d.rectangle((x,0,x+22,1100),INK)
    # Overhead valance masks the window rails above the title.
    d.rectangle((0,0,1080,120),INK)
    d.rectangle((0,120,1080,128),SUN)
    d.rectangle((0,1000,1080,1140),"#573446")
    for x,y in ((54,437),(1027,437)):
        d.line((x,0,x,y),INK,8)
        d.ellipse((x-34,y-15,x+34,y+50),SUN)
        d.pieslice((x-95,y-80,x+95,y+80),180,360,INK)
    return im


def actor(d, female, cx, cy, scale, t, speaking, volume, reaction, place):
    # Local coordinates face inward. Head, brows, lids, jaw and arm move independently.
    side = -1 if female else 1
    hair = "#322039" if female else "#202139"
    skin, shade = ("#f3ad77","#c56a55") if female else ("#cb7855","#994439")
    shirt, seam = ("#ed5561","#ab3552") if female else ("#168e93","#135676")
    if place in ("Office","Interview room"):
        shirt, seam = ("#52418d","#342e69") if female else ("#30518b","#193765")
    elif place in ("Metro","Airport"):
        shirt, seam = ("#0f9182","#11625c") if female else ("#de724a","#a54132")
    elif place in ("Market","Bookshop"):
        shirt, seam = ("#784097","#4b286d") if female else ("#3166aa","#234574")
    beat = sin(t*6 + female*2)
    def xy(x,y):
        return (cx+side*x*scale, cy+y*scale)
    def oval(x,y,w,h,c):
        a,b = xy(x,y)
        d.ellipse((a-w*scale,b-h*scale,a+w*scale,b+h*scale),c)
    def line(points,c,w):
        d.line([xy(*p) for p in points],c,max(1,int(w*scale)),joint="curve")
    def poly(points,c):
        d.polygon([xy(*p) for p in points],c)
    if female:
        oval(-46,22,160,228,hair)
        oval(-154,18,78,114,hair)
    oval(-10,329,201,198,seam)
    oval(0,334,184,194,shirt)
    line([(-120,245),(-138,322)],seam,12)
    oval(0,155,75,52,seam)
    oval(0,145,62,48,skin)
    line([(0,98),(0,154)],shade,84)
    if female:
        line([(-72,164),(-18,230),(72,169)],SUN,6)
        oval(-18,230,11,14,SUN)
    else:
        poly([(-68,140),(0,196),(-64,225),(-98,163)],MINT)
        poly([(64,139),(0,196),(61,220),(91,163)],MINT)
    if place in ("Interview room", "Office"):
        poly([(-75,167),(0,195),(78,167),(0,324)],PAPER)
        if not female:
            poly([(-17,197),(18,197),(10,215),(21,280),(0,321),(-21,280),(-10,215)],"#bf4152")
        line([(-83,166),(-101,232),(-72,238),(0,329),(77,238),(104,232),(81,166)],seam,9)
    elif place in ("Metro","Airport","Classroom"):
        line([(-113,179),(-88,223),(-82,318)],INK,37)
        line([(-113,179),(-88,223),(-82,318)],"#52607b",21)
        line([(-102,267),(-63,264)],SUN,14)
    elif place == "Market" and female:
        line([(-77,167),(-87,224),(84,224),(74,167)],PAPER,12)
        poly([(-92,220),(91,220),(131,370),(-128,370)],"#278574")
    angle = (.85+beat*.21 if speaking else .18)
    hand = (112+60*cos(angle),268-152*sin(angle)) if speaking else (120,366)
    line([(106,226),(138,268),hand],seam,60)
    oval(*hand,34,39,skin)
    for i in range(3):
        line([(hand[0]+i*10,hand[1]),(hand[0]+i*18,hand[1]-61+i*6)],skin,15)
    line([hand,(hand[0]-35,hand[1]-26)],skin,18)
    cy += scale*(beat*(7 if speaking else 3) - reaction*12)
    cx += side*scale*(beat*4+reaction*9)
    oval(-12,-48,158,157,hair)
    oval(11,-4,133,150,shade)
    oval(17,-12,131,150,skin)
    oval(-108,14,30,39,skin)
    oval(-112,16,14,21,shade)
    if female:
        oval(-110,54,10,17,SUN)
        oval(-56,-136,106,62,hair)
        oval(94,-143,78,58,hair)
        oval(-95,-78,38,78,hair)
        line([(-139,-132),(-110,-154),(-68,-166)],"#59334d",9)
    else:
        oval(-15,-152,150,66,hair)
        oval(95,-153,80,50,hair)
        poly([(43,-159),(157,-237),(143,-150)],hair)
        oval(-103,-83,36,77,hair)
        line([(-110,-161),(-47,-188),(25,-184)],"#393852",10)
    blink = (t+female*1.4)%3.35 < .12
    for x in (-23,94):
        lift = reaction*14 + (beat*4 if speaking else 0)
        line([(x-28,-49-lift),(x-8,-56-lift),(x+23,-53-lift)],hair,10)
        if blink:
            line([(x-25,-6),(x+24,-6)],hair,7)
        else:
            oval(x,-7,27,30,PAPER)
            oval(x+9,-6,17,24,hair)
            oval(x+13,-15,6,7,"white")
    oval(-43,42,24,10,"#e67b62" if female else "#b95948")
    line([(48,4),(61,24),(44,28)],shade,6)
    if speaking and volume>.12:
        h = 8+21*volume
        oval(41,76,34,h,"#612638")
        oval(41,76+h*.55,19,h*.32,"#ff8474")
        line([(20,76-h*.55),(61,76-h*.55)],PAPER,6)
    elif reaction>.7:
        oval(41,76,13,17,hair)
    else:
        line([(10,66),(27,78),(51,79),(71,67)],hair,7)


def cafe(mode,t):
    im = room(mode).copy()
    d = ImageDraw.Draw(im)
    for i in range(10):
        x = (i*197+t*23)%1080
        y = 460+(i*131-t*32)%540
        d.ellipse((x,y,x+8,y+8),PAPER)
    if mode == 1:
        # Hanging vines in the afternoon.
        for vine in range(4):
            x = [10,77,1008,1075][vine]
            for n in range(12):
                y = 430+n*25
                a = x+sin(t*2+vine+n*.4)*9
                d.ellipse((a-20,y,a+18,y+45), "#17645e" if n%2 else "#32866c")
    elif mode == 2:
        for i in range(30):
            x,y = (i*83+40)%1080,(i*67+80)%620
            r = 2+2*sin(t*3+i)
            d.ellipse((x-r,y-r,x+r,y+r),PAPER)
    return im


def scene(place, mode, t, who, elapsed, volume, close=False):
    if place=="Cafe":
        im = cafe(mode,t)
    elif place=="Metro":
        im = Image.new("RGB",(1080,1920),INK)
        sets_art.metro(ImageDraw.Draw(im),t,font(41))
    else:
        im = sets_art.backdrop(place,font(41)).copy()
    d = ImageDraw.Draw(im)
    if place=="Airport":
        sets_art.plane(d,t)
    if place=="Video call":
        close=False
    for name in (("B","A") if who=="A" else ("A","B")):
        speaking = name==who
        focus = (1 if speaking else -1) if who else 0
        zoom = 1 + focus*.135 + .035*min(elapsed,2)
        x = 275 if name=="A" else 805
        if place=="Video call":
            focus = 0
            zoom = 1.08 + .045*speaking
        if close:
            if not speaking:
                continue
            x = 414 if name=="A" else 666
            zoom = 1.48 + .06*min(1,elapsed)
        actor(d,name=="B",x+(1 if name=="A" else -1)*focus*52,
              (777 if close else 727)+sin(t*3+focus)*6,zoom,t,speaking,volume,
              max(0,1-elapsed*2) if focus<0 else 0,place)
    if place != "Cafe":
        sets_art.foreground(d,place,t)
        return im
    d.rectangle((0,1048,1080,1128),"#c57550")
    d.rectangle((0,1050,1080,1061),"#ffc382")
    for x in (154,833):
        d.ellipse((x-12,1080,x+120,1104),"#884548")
        d.ellipse((x+67,995,x+132,1066),outline=PAPER,width=12)
        d.rounded_rectangle((x,986,x+96,1090),21,PAPER)
        d.ellipse((x,976,x+96,1002),"#ffe1bc")
        d.ellipse((x+8,983,x+88,998),"#63343c")
        for i in (20,50):
            line = [(x+i+6*sin(t*4+j*.15),963-j) for j in range(45)]
            d.line(line,"#ffefcf",4)
    return im


# Portrait adaptation of the Creator Motion Graphics beats in ai-video-editor.
NIGHT = "#101119"
YELLOW = "#ffdf43"


def kinetic(d, text, marks, elapsed, cy, height):
    """Anchor each word to its final position before animating its entrance."""
    rows, step, face = layout(text, 864, height, 108, False)
    if len(rows)>1 and len(rows[-1])==1 and len(rows[-2])>=3:
        pair = rows[-2][-1:] + rows[-1]
        if face.getlength(" ".join(pair)) <= 864:
            rows = rows[:-2] + [rows[-2][:-1], pair]
    words = text.split()
    accent = max(range(len(words)), key=lambda i: (len(words[i].strip(".,?!")), i))
    y = cy - (len(rows)-1)*step/2
    index = 0
    for row in rows:
        left = 518 - face.getlength(" ".join(row))/2
        for word in row:
            width = face.getlength(word)
            start = marks[index] if index < len(marks) else 0
            age = elapsed-start
            # A faint complete line keeps the phrase readable on mute.
            color = "#9296a7" if age < 0 else PAPER
            jump = 0
            if age >= 0:
                jump = 14*(1-min(1, age/.12))**3
                if index == accent:
                    end = left+(width+18)*min(1,age/.15)
                    d.polygon([(left-10,y+step*.31),(end,y+step*.25),
                               (end,y+step*.32),(left-8,y+step*.38)],YELLOW)
                    color = YELLOW
            d.text((left,y+jump),word,color,face,anchor="lm")
            left += width+face.getlength(" ")
            index += 1
        y += step


def creator_card(im, data, seg, elapsed, t, total):
    """One clean reveal per lesson. The original character scene stays above the text."""
    hook = seg["kind"]=="hook"
    d = ImageDraw.Draw(im)
    split = 1080 if hook else 963
    d.polygon([(0,split+18),(1080,split-43),(1080,1920),(0,1920)],NIGHT)
    d.line((0,split+18,1080,split-43),YELLOW,9)
    if hook:
        kinetic(d,data["hook"].upper(),seg["marks"],elapsed,1280,378)
        label(d,seg["cue"],1550,47,MINT,130,822,tamil=seg["cue"].startswith("எ"))
    else:
        kinetic(d,data["phrase"],seg["marks"],elapsed,1156,380)
        entry = min(1, max(0,(elapsed-.17)/.28))
        if entry:
            y = 1460+int(80*(1-entry)**3)
            d.rounded_rectangle((78,y-103,966,y+103),32,"#232739")
            label(d,data["tamil"],y,50,MINT,186,805,tamil=True,x=522)
        label(d,"Repeat it aloud",1630,39,PAPER,70)
    d.rounded_rectangle((104,1710,935,1718),4,"#414254")
    d.rounded_rectangle((104,1710,104+831*t/total,1718),4,YELLOW)
    return im


VISUALS = ("warm-canvas", "clean-tech", "chalk-talk", "software-walkthrough",
           "pop-info", "data-story", "creator-motion-graphics")
# Start a new cycle after the last creator pilot. Only published reels advance it.
PILOT = "reel|quiz|@Cafe|Go or went?|Did you go?"


def next_visual(history):
    start = history.index(PILOT)+1 if PILOT in history else 0
    return VISUALS[sum(k.startswith("reel|") for k in history[start:]) % len(VISUALS)]


THEMES = {
    "warm-canvas": ("#f6e7d3","#fffaf1","#382116","#a43f22"),
    "clean-tech": ("#dfeefa","#ffffff","#102752","#1552ce"),
    "chalk-talk": ("#103c34","#17463d","#ffffe7","#ffe390"),
    "software-walkthrough": ("#192037","#292e49","#ffffff","#99e8ff"),
    "pop-info": ("#ff805f","#fff5d3","#221647","#773497"),
    "data-story": ("#080f20","#121d33","#efffff","#49e7be"),
}


def themed(im, data, seg, t, total, name):
    bg, card, ink, accent = THEMES[name]
    kind = seg["kind"]
    dt = t-seg["start"]
    ease = 1-max(0,1-dt/.38)**3
    d = ImageDraw.Draw(im)
    d.rectangle((0,984,1080,1920),bg)
    y = 1080+int(85*(1-ease))
    box = (65,y,971,y+587)
    if name == "warm-canvas":
        d.rectangle((81,y+16,987,y+603),"#dac3a6")
        d.rectangle(box,card)
        d.rectangle((67,y,80,y+587),accent)
        d.line((130,y+586,130+765*ease,y+586),accent,4)
    elif name == "clean-tech":
        d.rounded_rectangle(box,55,card)
        for i in range(5):
            x = 120+i*162
            d.rounded_rectangle((x,y+32,x+145,y+43),5,accent if i<5*t/total else bg)
    elif name == "chalk-talk":
        d.rectangle(box,card,"#c0d5bd",4)
        for j in range(3):
            d.line([(156+i*7,y+573+3*sin(i*.3+j)+j*3) for i in range(2+int(99*ease))],accent,3)
        d.rounded_rectangle((749,y+559,876,y+578),6,ink)
    elif name == "software-walkthrough":
        d.rounded_rectangle(box,24,card)
        for i,c in enumerate(("#ff746d",SUN,MINT)):
            x = 103+i*35
            d.ellipse((x,y+28,x+19,y+47),c)
        d.line((65,y+78,971,y+78),accent,2)
        x = 894-100*ease
        d.polygon([(x,y+515),(x+12,y+582),(x+28,y+558),(x+61,y+550)],accent)
    elif name == "pop-info":
        d.rounded_rectangle((80,y+17,986,y+604),72,ink)
        d.rounded_rectangle(box,72,card,ink,9)
        x = 300 if seg.get("who")=="A" else 730
        d.polygon([(x-88,y+10),(x,y-119),(x+50,y+10)],card)
        for i in range(3):
            d.line((850,y+50+i*23,850+60*ease,y+21+i*43),accent,9)
    else:
        d.rounded_rectangle(box,24,card)
        for i in range(30):
            x = 108+i*27
            h = 18+int(48*abs(sin(i*.48)))
            d.rectangle((x,y+91-h,x+16,y+91),accent if i<30*t/total else "#33425e")
    title = data["scene"].upper()
    if name == "data-story":
        title += f"   /   {round(100*t/total)}%"
    label(d,title,y+132,34,accent,68,765,x=518)
    if kind=="question":
        options = seg.get("choices")
        if options:
            for i,opt in enumerate(options):
                label(d,"AB"[i]+"   "+opt,y+245+i*153,54,ink,145,783,x=518)
        else:
            label(d,data["tamil"],y+315,57,ink,265,780,tamil=True,x=518)
        label(d,f"Your turn   {max(1,3-int(dt))}",y+534,41,accent,x=518)
    else:
        text = seg["text"]
        sub = seg.get("tip") or {"hook":seg.get("cue"),"phrase":data["tamil"],
              "answer":data["meaning"],"line":{"A":"Ravi","B":"Priya"}.get(seg.get("who"))}.get(kind)
        active = sum(v<=dt-.08 for v in seg["marks"])-1
        label(d,text,y+293,73,ink,245,788,active=active,x=518)
        if sub:
            label(d,sub,y+493,42,accent,144,763,tamil=any("஀"<=c<="௿" for c in sub),x=518)
    label(d,"@pesalam.english",1810,32,ink)
    return im


def frame(data, seg, t, total, mode):
    elapsed = t-seg["start"]
    env = seg.get("env", [])
    idx = int((elapsed-.08)*24)
    level = env[idx] if 0 <= idx < len(env) else 0
    who = seg.get("who") if seg["kind"]=="line" else None
    im = scene(data["scene"],mode,t,who,elapsed,level,seg.get("close", False))
    d = ImageDraw.Draw(im)
    if data.get("visual") in THEMES:
        return themed(im,data,seg,t,total,data["visual"])
    if seg["kind"] in ("hook","phrase"):
        return creator_card(im,data,seg,elapsed,t,total)
    d.rounded_rectangle((273,112,807,207),45,INK)
    label(d,data["scene"].upper(),159,32,MINT,68,480)
    d.rectangle((0,1128,1080,1920),INK)
    d.rectangle((0,1128,1080*t/total,1139),SUN)
    kind = seg["kind"]
    if kind == "answer":
        label(d,"ANSWER   /   "+seg["answer"],1220,41,MINT)
        label(d,data["phrase"],1350,66,SUN,200)
        label(d,data["meaning"],1540,43,PAPER,180)
    elif kind == "question":
        sec = 3-int(elapsed)
        label(d, f"YOUR TURN   /   {sec}",1220,40,SUN)
        if "choices" in seg:
            for i, option in enumerate(seg["choices"]):
                label(d, "AB"[i]+"   "+option,1360+173*i,52,PAPER,161)
        else:
            label(d,data["tamil"],1440,59,PAPER,305,tamil=True)
    else:
        active = sum(v<=elapsed-.08 for v in seg["marks"])-1
        label(d,seg["text"],1324,72,PAPER,286,active=active)
        label(d,seg.get("tip") or {"A":"Ravi","B":"Priya"}.get(who,""),
              1557,43,MINT,155)
    label(d,"@pesalam.english",1703,32,"#b6bbd4")
    return im


def carousel(data, style, cta, mode):
    paths = []
    cards = [None,*data["items"],None]
    for i,item in enumerate(cards):
        im = scene(data["scene"],mode,i*.5,None,0,0).crop((0,0,1080,1350))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((54,58,1026,177),42,INK)
        label(d,f"PESALAM ENGLISH     /     {i+1:02} OF 07",116,35,MINT)
        if item:
            d.rounded_rectangle((54,215,1026,1264),46,INK)
            label(d,style.upper()+"    /    "+str(i),302,38,SUN)
            if "wrong" in item:
                label(d,"Avoid: "+item["wrong"],437,49,"#ff9986",156)
            label(d,item["phrase"],620 if "wrong" in item else 537,67,PAPER,200)
            label(d,item["tamil"],820,48,MINT,172,tamil=True)
            label(d,item["meaning"],987,43,SUN,140)
            label(d,item["example"],1140,42,PAPER,170)
        else:
            d.rounded_rectangle((54,212,1026,499),45,INK)
            label(d,data["hook"] if i==0 else "Your turn. Try one aloud!",352,67,PAPER,260)
            label(d,"Swipe for five examples  ›" if i==0 else cta,1222,47,SUN,175)
        path=f"slide{i}.jpg"
        im.save(path,quality=94)
        paths.append(path)
    return paths
