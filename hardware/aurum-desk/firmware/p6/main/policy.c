#include "policy.h"
#include <string.h>
bool energy_valid(Energy p) {
    return p.supply<=C1_AUTO && (p.seconds==60 || p.seconds==300 || p.seconds==900 || p.seconds==1800);
}
bool saver(Energy p,bool external) {
    return p.supply==SAVER || (p.supply==C1_AUTO && !external);
}
unsigned backoff(unsigned attempt) {return attempt<6 ? 1U<<attempt : 60;}

// Only one standard, uncompressed Internet question. Never relay DNS upstream.
size_t dns_reply(uint8_t *p,size_t n,size_t cap) {
    if(n<17 || n>cap || (p[2]&0xf8) || p[4] || p[5]!=1 || p[6] || p[7] || p[8] || p[9])return 0;
    size_t pos=12;
    while(pos<n && p[pos]) {
        if(p[pos]>63 || pos+p[pos]+1>=n) return 0;
        pos+=p[pos]+1;
    }
    if(pos>266 || pos+5>n || p[pos+3] || p[pos+4]!=1) return 0;
    bool ipv4=!p[pos+1] && p[pos+2]==1;
    pos+=5;
    static const uint8_t answer[]={0xc0,12,0,1,0,1,0,0,0,0,0,4,192,168,4,1};
    if(ipv4 && pos+sizeof answer>cap) return 0;
    p[2]=0x84|(p[2]&1);
    p[3]=0;
    p[7]=ipv4;
    p[10]=p[11]=0;
    if(!ipv4) return pos;
    memcpy(p+pos,answer,sizeof answer);
    return pos+sizeof answer;
}
