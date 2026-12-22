"""Original location illustrations on the 1080-wide portrait stage."""
from functools import lru_cache
from math import sin, cos
from PIL import Image, ImageDraw

NAVY, WHITE, GOLD = "#192945", "#fff6db", "#ffcb52"


def plant(d, x, y):
    for i in range(7):
        a = (i-3)*.36
        u,v = x+95*sin(a),y-155*cos(a)
        d.line((x,y,u,v),"#146057",8)
        d.ellipse((u-23,v-49,u+23,v+37),("#218971","#10605d","#83bf76")[i%3])
    d.polygon([(x-67,y-10),(x+67,y-10),(x+46,y+91),(x-46,y+91)],"#d66c48")
    d.rectangle((x-73,y-14,x+73,y+8),GOLD)


def clock(d,x,y):
    d.ellipse((x-66,y-66,x+66,y+66),WHITE,NAVY,9)
    for i in range(12):
        a = i*.524
        d.line((x+45*cos(a),y+45*sin(a),x+53*cos(a),y+53*sin(a)),NAVY,4)
    d.line([(x-28,y-15),(x,y),(x+17,y-38)],NAVY,7)


@lru_cache(maxsize=10)
def backdrop(place, font):
    im = Image.new("RGB",(1080,1920),NAVY)
    d = ImageDraw.Draw(im)
    def panel(box, color, radius=16):
        d.rounded_rectangle(box,radius,color)
    def sign(text,x,y):
        d.text((x,y),text,WHITE,font,anchor="mm")
    if place in ("Office","Interview room"):
        interview = place=="Interview room"
        d.rectangle((0,0,1080,1128),"#dfaa79" if interview else "#a0d8de")
        if interview:
            for i in range(0,1080,44):
                d.rectangle((i,0,i+9,1100),"#c48963")
            panel((301,246,779,428),NAVY)
            sign("PEOPLE  /  HR",540,337)
            for x in (107,919):
                panel((x-65,310,x+65,489),WHITE)
                d.ellipse((x-23,394,x+23,440),GOLD)
                for j in range(3):
                    d.line((x-42,340+j*15,x+42,340+j*15),NAVY,4)
        else:
            for x in range(0,1080,160):
                d.rectangle((x,0,x+11,1080),"#628aab")
            panel((240,237,842,752),NAVY)
            panel((250,247,832,741),WHITE)
            for i in range(12):
                x,y = 285+i%4*137,289+i//4*125
                panel((x,y,x+97,y+90),[GOLD,"#ef8065","#6bcfb7"][i%3],4)
                d.line((x+15,y+24,x+70,y+24),NAVY,5)
                d.line((x+15,y+39,x+53,y+39),NAVY,4)
            clock(d,945,338)
        for x in (42,1030):
            plant(d,x,781)
    elif place=="Classroom":
        d.rectangle((0,0,1080,1128),"#ffc579")
        panel((40,215,1040,861),"#874433")
        panel((59,234,1021,842),"#145452")
        for i,word in enumerate(("ABC", "ENGLISH", "123")):
            sign(word,184+356*i,333)
        d.line((426,378,654,368),GOLD,5)
        for i in range(5):
            d.line((127,456+65*i,940,456+65*i),"#31716a",3)
        d.polygon([(450,585),(540,445),(630,585)],outline=WHITE,width=6)
        d.line((540,445,540,585),GOLD,4)
    elif place=="Bookshop":
        d.rectangle((0,0,1080,1128),"#64344a")
        for row in range(6):
            y=210+row*166
            d.rectangle((0,y,1080,y+17),"#cb7c4e")
            for j in range(27):
                x=j*41
                top=y-90-(j*37+row*53)%55
                color=[GOLD,"#ce5964","#519f98","#9576ac",WHITE][(row+j*3)%5]
                panel((x,top,x+35,y-1),color,4)
                d.rectangle((x+4,top+15,x+30,top+24),NAVY)
                d.rectangle((x+4,y-22,x+30,y-17),NAVY)
        panel((315,262,765,375),NAVY)
        sign("BOOKS",540,318)
    elif place=="Market":
        d.rectangle((0,0,1080,1128),"#ffdc90")
        for i in range(12):
            x = i*90
            c = "#ed5246" if i%2 else WHITE
            d.rectangle((x,0,x+90,306),c)
            d.ellipse((x,254,x+90,356),c)
        for j in range(4):
            for i in range(15):
                fruit(d,39+i*75,443+j*160,34,(i//5+j)%3)
            d.rectangle((0,470+j*160,1080,532+j*160),"#9f4b32")
            d.rectangle((0,473+j*160,1080,486+j*160),"#df8951")
    elif place=="Airport":
        d.rectangle((0,0,1080,1128),"#86d8ee")
        d.ellipse((735,311,963,539),"#fff1ab")
        for x in range(0,1081,270):
            d.rectangle((x,0,x+14,1100),"#52788f")
        d.rectangle((0,685,1080,1128),"#7492a8")
        for x in range(0,1080,180):
            d.rectangle((x,722,x+108,738),WHITE)
        panel((66,245,518,369),NAVY)
        sign("GATE   12",241,308)
        d.line((390,308,468,308),GOLD,9)
        d.line([(440,282),(470,308),(440,334)],GOLD,9)
    elif place=="Video call":
        for x,c in [(0,"#7072bc"),(540,"#f1a175")]:
            d.rectangle((x,0,x+540,1128),c)
            panel((x+44,270,x+494,449),NAVY)
            sign("RAVI" if not x else "PRIYA",x+270,357)
            plant(d,x+81,899)
        d.rectangle((533,0,547,1128),NAVY)
    else:
        raise ValueError(place)
    return im


def fruit(d,x,y,r,index):
    d.ellipse((x-r,y-r,x+r,y+r),["#e63e40","#ff9319","#a6c939"][index])
    d.ellipse((x,y-r-13,x+r,y-r+4),"#1d704c")
    d.arc((x-r+9,y-r+9,x+r-9,y+r-9),193,254,WHITE,5)


def metro(d,t,font):
    d.rectangle((0,0,1080,1128),"#9de0ed")
    for i in range(13):
        x=(i*110-165*t)%1430-180
        y=506+(i*49)%210
        d.rectangle((x,y,x+104,880),"#6696b0")
        for k in range(4):
            d.rectangle((x+19,y+19+k*59,x+75,y+40+k*59),WHITE)
    d.rectangle((0,0,1080,327),"#d2e8e8")
    d.rectangle((0,268,1080,304),"#0477a3")
    d.rounded_rectangle((251,224,829,342),24,NAVY)
    d.text((540,282),"CHENNAI  METRO",GOLD,font,anchor="mm")
    d.rectangle((0,831,1080,1128),"#306798")
    for x in (35,540,1045):
        d.rectangle((x-13,323,x+13,1128),"#496980")
        d.rectangle((x-8,323,x-1,1128),WHITE)
    for x in (120,404,675,960):
        u=x+15*sin(t*3)
        d.line((x,320,u,420),NAVY,13)
        d.line([(u,403),(u-47,478),(u+47,478),(u,403)],GOLD,17,joint="curve")


def plane(d,t):
    x=int((t*132)%1730)-350
    y=549-int(x*.09)
    d.rounded_rectangle((x,y,x+338,y+50),26,WHITE)
    d.polygon([(x,y+31),(x-34,y-63),(x+6,y-63),(x+76,y+29)],"#d84050")
    d.polygon([(x+147,y+16),(x+65,y-80),(x+117,y-80),(x+233,y+16)],WHITE)
    for i in range(8):
        d.ellipse((x+88+i*27,y+13,x+100+i*27,y+25),NAVY)


def foreground(d,place,t):
    if place=="Video call":
        d.rounded_rectangle((370,991,710,1108),56,NAVY)
        for i in range(13):
            x=418+i*20
            h=9+22*abs(sin(t*6+i))
            d.line((x,1050-h,x,1050+h),"#72e9bb",9)
        return
    if place in ("Metro","Airport"):
        x=893 if place=="Airport" else 40
        d.rounded_rectangle((x+64,853,x+158,1032),18,outline=NAVY,width=17)
        d.rounded_rectangle((x,956,x+222,1170),30,"#d96147",NAVY,8)
        for i in range(4):
            d.line((x+40+i*48,986,x+40+i*48,1140),"#a83738",12)
        return
    d.rectangle((0,1048,1080,1128),"#a45b42")
    d.rectangle((0,1048,1080,1063),"#ffba75")
    if place=="Market":
        for j in range(2):
            for i in range(10):
                fruit(d,55+110*i+33*j,1020+87*j,53,(i+j)%3)
    elif place in ("Classroom","Bookshop"):
        for i in range(4):
            x=50+(i%2)*28
            y=1004-i*44
            d.rounded_rectangle((x,y,x+246,y+45),9,[GOLD,NAVY,"#179875","#cb4257"][i])
            d.rectangle((x+46,y+9,x+246,y+33),WHITE)
    else:
        x=413 if place=="Office" else 730
        d.rounded_rectangle((x,892,x+271,1058),12,NAVY)
        d.ellipse((x+118,959,x+154,995),WHITE)
        d.rounded_rectangle((x-21,1053,x+292,1072),9,"#849eb9")
