import math
import lessons
import post
import studio
from PIL import Image, ImageDraw
from studio import NIGHT, MINT, PAPER, YELLOW, label

lesson = dict(scene="Cafe", hook="Go or went?", phrase="Did you go?", wrong="Did you went?",
              meaning="After did, use the base verb.", tamil="நீ போனாயா?",
              caption="Did you go?\n\nDid already marks the past. Use go, not went.\n\nYour turn! Did you ___ breakfast today? (eat / ate)",
              hashtags=["#PesalamEnglish","#SpokenEnglish","#EnglishThroughTamil","#EnglishQuiz","#LearnEnglish"],
              shot="payoff", dialogue=[dict(speaker=s,text=t) for s,t in zip("ABAB",[
                  "You missed the concert!", "Did you go?", "I was on stage!", "Wait, you were the drummer?"])])
base_frame = studio.frame


def motion(data, seg, t, total, mode):
    kind = seg["kind"]
    if kind not in ("question","answer"):
        return base_frame(data,seg,t,total,mode)
    im = Image.new("RGB",(1080,1920),NIGHT)
    d = ImageDraw.Draw(im)
    dt = t-seg["start"]
    for x in range(-100,1200,64):
        for y in range(0,1920,64):
            a = x + (t*14)%64
            d.ellipse((a,y,a+4,y+4),"#30303d")
    reveal = kind=="answer"
    label(d,"DID YOU",392,139,PAPER,210)
    label(d,"GO OR WENT?",564,107,YELLOW,179)
    choices = seg.get("choices") or ([data["phrase"],data["wrong"]] if seg["answer"]=="A" else [data["wrong"],data["phrase"]])
    for i,choice in enumerate(choices):
        y = 844+i*232
        x = 515 if reveal else 515+(-1)**i * 1100*max(0,1-(dt-i*.08)/.28)**3
        right = choice==data["phrase"]
        col = (MINT if right else "#ff7974") if reveal else PAPER
        d.rounded_rectangle((x-422,y-91,x+422,y+91),36,"#202531",col,6)
        label(d,"AB"[i],y,57,col,x=x-338)
        label(d,choice,y,71,col,135,640,x=x+48)
        if reveal and not right:
            d.line((x-226,y+18,x-226+553*min(1,dt/.3),y-18),col,10)
    if reveal:
        label(d,"DID + BASE VERB",1370,76,MINT,130)
        label(d,"Did you go?",1515,63,PAPER)
    else:
        d.arc((429,1280,601,1452),-90,270-dt*120,YELLOW,12)
        label(d,str(max(1,math.ceil(3-dt))),1366,70,PAPER,x=515)
        label(d,"Pick A or B",1550,52,PAPER)
    label(d,"@pesalam.english",1690,33,"#aaaec3")
    return im


if __name__ == "__main__":
    history = post.load_history()
    key = lessons.validate(lesson,"reel","quiz",history)
    studio.frame = motion
    path = post.build_story_reel(lesson,"quiz")
    if not post.DRY_RUN:
        media = post.post_reel(path,lesson["caption"]+"\n\n"+" ".join(lesson["hashtags"]))
        post.save_history(history+[key])
        post.report_permalink(media)
