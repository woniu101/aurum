#include "desk.h"
#ifdef DESK_P6
#include "p6.h"
#endif
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef ESP_PLATFORM
#include "qrcode.h"
#endif

static int width(int h, const char *s) {
    int w = 0;
    while (*s) w += next(h,&s)->w;
    return w;
}
static void right(int x,int y,int h,const char *s) {
    label(x-width(h,s),y,h,s);
}
static void inverse(int x,int y,int w,int h) {
    for (int j=y;j<y+h;j++)
        for (int i=x;i<x+w;i++)
            if ((unsigned)i < WIDTH && (unsigned)j < HEIGHT)
                frame[j*STRIDE+i/8] ^= 128u>>(i%8);
}
// Monochrome reduction of the rounded tile, angled legs and base in public/favicon.svg.
static void brand(int x,int y) {
    const uint16_t rows[] = {0x1ff8,0x7ffe,0x7ffe,0xfe7f,0xfc3f,0xfc3f,0xf81f,0xf99f,
                            0xf18f,0xf18f,0xe007,0xfc3f,0xffff,0x7ffe,0x7ffe,0x1ff8};
    for(int j=0;j<16;j++) for(int i=0;i<16;i++)
        if(rows[j]&(0x8000>>i)) ink(x+i,y+j);
    int pos=x+20;
    for (const char *s="AURUM"; *s; ++s) {
        char one[2]={*s,0};
        label(pos,y+1,14,one);
        pos+=width(14,one)+1;
    }
}
static void arrow(int x,int y,int side,int delta) {
    int t = side>=16?3:2;
    if (!delta) { rect(x,y+side/2-1,side,t); return; }
    int offset = delta>0?side-t:0;
    rect(x+offset,y,t,side);
    rect(x,y+side-t-offset,side,t);
    for (int i=0; i<=side-t; ++i) rect(x+i,y+side-t-i,t,t);
}
static void amount(char *dst,size_t size,int value) {
    if (value) snprintf(dst,size,"%d.%02d",value/100,value%100);
    else snprintf(dst,size,"--");
}
static void price(int x,int y,int available,int height,int cents,int prev) {
    char s[20];
    amount(s,sizeof s,cents);
    int side = height>=54 ? 18:12;
    int extra = prev && cents ? side+9:0;
    static const int sizes[]={68,54,44,34,24,18,14};
    int h=14;
    for (unsigned i=0;i<sizeof(sizes)/sizeof(*sizes);i++) {
        h=sizes[i];
        if(h<=height && width(h,s)+extra<=available) break;
    }
    int w=width(h,s);
    int left=x+(available-w-extra)/2;
    label(left,y+(height-h)/2,h,s);
    if(extra) arrow(left+w+9,y+(height-side)/2,side,cents-prev);
}
static void plot(const Quote *q) {
    if(q->count<2) { label(97,72,14,"暂无数据"); return; }
    int lo=q->points[0],hi=lo;
    for(unsigned i=1;i<q->count;i++){
        if(q->points[i]>hi) hi=q->points[i];
        if(q->points[i]<lo) lo=q->points[i];
    }
    int last=0;
    for(int i=0;i<230;i++) {
        int pos=i*(q->count-1),a=pos/229,r=pos%229;
        int b=a+1<(int)q->count?a+1:a;
        int64_t v=(int64_t)(q->points[a]-lo)*(229-r)+(int64_t)(q->points[b]-lo)*r;
        int y = hi==lo ? 78 : 92-(int)(v*28/((int64_t)(hi-lo)*229));
        if(!i) last=y;
        rect(9+i,y<last?y:last,1,abs(last-y)+2);
        last=y;
    }
    rect(236,last-2,5,6);
}
void desk_draw(unsigned mode,const Quote *q,Prefs p) {
    memset(frame,0,BYTES);
    brand(5,4);
    label(89,5,14,bank_label(p.bank));
    const char *kind=p.sell?"卖出价":"买入价";
    char info[60];
    if(mode==2) snprintf(info,sizeof info,"元/克");
    else if(mode==3 && q->count) snprintf(info,sizeof info,"%u分钟 %s",q->count,kind);
    else snprintf(info,sizeof info,"%s 元/克",kind);
    right(245,5,14,info);
    int value = p.sell ? q->sell : q->buy;
    int prev = p.sell ? q->prev_sell : q->prev_buy;
    if(mode==0) {
        price(3,23,244,54,value,prev);
        char base[20],diff[20];
        amount(base,sizeof base,prev);
        if(value && prev) {
            int d=value-prev;
            snprintf(diff,sizeof diff,"%s%d.%02d",d<0?"-":"+",abs(d)/100,abs(d)%100);
            snprintf(info,sizeof info,"昨收 %s    %s",base,diff);
        } else snprintf(info,sizeof info,"昨收 %s",base);
        int h=width(18,info)>236?14:18;
        label((WIDTH-width(h,info))/2,78,h,info);
    } else if(mode==1) {
        price(2,27,246,68,value,0);
    } else if(mode==2) {
        label(10,33,18,"买入价");
        label(10,71,18,"卖出价");
        price(69,24,176,34,q->buy,q->prev_buy);
        price(69,62,176,34,q->sell,q->prev_sell);
    } else {
        price(3,23,244,34,value,prev);
        plot(q);
    }
    rect(5,99,240,1);
    label(10,104,14,q->status);
    if(strcmp(q->status,"报价")) inverse(5,102,width(14,q->status)+10,18);
    for(unsigned i=0;i<4;i++) rect(91+i*8,109,i==mode?6:3,4);
    right(245,104,14,q->time);
}

#ifdef ESP_PLATFORM
static void qr(esp_qrcode_handle_t code) {
    int size=esp_qrcode_get_size(code);
    int scale=122/(size+8), pos=(122-size*scale)/2;
    for (int y=0;y<size;y++) for(int x=0;x<size;x++)
        if(esp_qrcode_get_module(code,x,y)) rect(pos+x*scale,pos+y*scale,scale,scale);
}
#endif
void setup_draw(const Hotspot *ap,bool testing) {
    memset(frame,0,BYTES);
    if(testing || !ap->ssid[0]) {
        brand(88,30);
        const char *message = testing ? "连接中" : "等待设置";
        label((WIDTH-width(18,message))/2,70,18,message);
        return;
    }
#ifdef ESP_PLATFORM
    char text[86];
#ifdef DESK_P6
    unsigned view=setup_view();
    if(view&1) strcpy(text,"http://192.168.4.1/");
    else
#endif
    snprintf(text,sizeof text,"WIFI:T:WPA;S:%s;P:%s;;",ap->ssid,ap->pass);
    esp_qrcode_config_t cfg=ESP_QRCODE_CONFIG_DEFAULT();
    cfg.max_qrcode_version=4;
    cfg.display_func=qr;
    esp_qrcode_generate(&cfg,text);
    explicit_bzero(text,sizeof text);
#endif
    brand(125,6);
#ifdef DESK_P6
    const char *reason=view/2==AUTH?"请检查密码":view/2==MISSING?"未找到网络":
        view/2==TIMEOUT?"连接超时":view/2==STORAGE?"设置失败":NULL;
    if(view&1) {
        label(125,29,14,reason?reason:"已接入热点");
        label(125,51,18,"扫码打开设置");
        label(125,75,14,"按键切换二维码");
    } else {
        label(125,29,14,reason?reason:"扫码连接热点");
        label(125,48,14,ap->ssid);
        label(125,66,14,ap->pass);
    }
    rect(125,92,118,1);
    label(125,99,14,"192.168.4.1");
#else
    label(125,29,14,"扫码连接热点");
    label(125,48,14,ap->ssid);
    label(125,66,14,ap->pass);
    rect(125,87,118,1);
    label(125,96,14,"192.168.4.1");
#endif
}
