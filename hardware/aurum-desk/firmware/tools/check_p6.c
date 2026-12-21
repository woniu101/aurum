#include "desk.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

#define SETUP "\"mode\":1,\"bank\":2,\"sell\":0,\"poll\":5,\"rotate\":0"
int main(void) {
    Submission s;
    assert(!parse_settings("{" SETUP "}",&s));
    assert(parse_settings("{" SETUP ",\"supply\":0,\"seconds\":300}",&s));
    assert(!s.change_wifi && !saver(s.energy,false));
    assert(parse_settings("{" SETUP ",\"supply\":1,\"seconds\":60,\"ssid\":\"test\",\"password\":\"abcdefgh\"}",&s));
    assert(s.change_wifi && saver(s.energy,true) && saver(s.energy,false));
    assert(parse_settings("{" SETUP ",\"supply\":2,\"seconds\":900}",&s));
    assert(!saver(s.energy,true) && saver(s.energy,false));
    assert(!parse_settings("{" SETUP ",\"supply\":3,\"seconds\":300}",&s));
    assert(!parse_settings("{" SETUP ",\"supply\":0,\"seconds\":0}",&s));
    assert(!parse_settings("{" SETUP ",\"supply\":0,\"seconds\":60,\"ssid\":\"test\",\"password\":\"short\"}",&s));
    for(unsigned a=0;a<60;a++) assert(backoff(a)==(a<6?1U<<a:60));
    uint8_t query[64]={3,4,1,0,0,1,0,0,0,0,0,0,3,'a','b','c',0,0,1,0,1};
    uint8_t b[64];
    for(int n=0;n<21;n++) {
        memcpy(b,query,sizeof b);
        assert(!dns_reply(b,n,sizeof b));
    }
    assert(!dns_reply(query,21,36));
    memcpy(b,query,sizeof b);
    assert(dns_reply(b,21,sizeof b)==37 && b[7]==1 && b[33]==192 && b[36]==1);
    assert(!dns_reply(b,37,sizeof b));
    query[18]=28;
    assert(dns_reply(query,21,sizeof query)==21 && !query[7]);
    query[2]=1;
    query[12]=0xc0;
    assert(!dns_reply(query,21,sizeof query));
    puts("PASS P6 onboarding, power choices, reconnect limits and local DNS");
}
