#include "desk.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    Submission s;
    assert(parse_settings("{\"mode\":3,\"bank\":1,\"sell\":1,\"poll\":10,\"rotate\":180}",&s));
    assert(!s.change_wifi && s.prefs.bank==1 && s.mode==3);
    assert(parse_settings("{\"mode\":1,\"bank\":2,\"sell\":0,\"poll\":2,\"rotate\":0,\"ssid\":\"test\",\"password\":\"abcdefgh\"}",&s));
    assert(s.change_wifi && s.wifi.ssid[0]=='t');
    assert(!parse_settings("{\"mode\":1,\"bank\":2,\"sell\":0,\"poll\":2,\"rotate\":0,\"ssid\":\"test\",\"password\":\"1234567\"}",&s));
    assert(!parse_settings("{\"mode\":1,\"bank\":2,\"sell\":0,\"poll\":2,\"rotate\":0,\"ssid\":\"123456789012345678901234567890123\",\"password\":\"abcdefgh\"}",&s));
    assert(!parse_settings("{\"mode\":1,\"bank\":2,\"sell\":0,\"poll\":2,\"rotate\":0,\"ssid\":\"abc\\u0000\",\"password\":\"abcdefgh\"}",&s));
    assert(!parse_settings("{\"mode\":1,\"bank\":2,\"sell\":0,\"poll\":2,\"rotate\":60}",&s));
    assert(!parse_settings("{\"mode\":1,\"bank\":2,\"sell\":0,\"poll\":2.5,\"rotate\":0}",&s));
    assert(parse_settings("{\"mode\":3,\"bank\":5,\"sell\":1,\"poll\":300,\"rotate\":600}",&s));
    assert(!s.change_wifi && s.wifi.ssid[0]==0 && s.wifi.password[0]==0);
    assert(!parse_settings("{\"mode\":1,\"bank\":2,\"sell\":0,\"poll\":2,\"rotate\":0,\"ssid\":\"test\"}",&s));
    assert(!parse_settings("{\"mode\":4,\"bank\":2,\"sell\":0,\"poll\":2,\"rotate\":0}",&s));
    assert(!parse_settings("{\"mode\":2,\"bank\":256,\"sell\":0,\"poll\":2,\"rotate\":0}",&s));
    assert(!parse_settings("{\"mode\":1,\"bank\":2,\"sell\":0,\"poll\":1,\"rotate\":0}",&s));
    Quote q=samples[0];
    q.time="12/19 01:59:58";
    const char *status[]={"报价","离线旧报价","演示","过期","等待联网","校时中","获取失败"};
    for(int b=0;b<BANKS;b++) for(int i=0;i<7;i++) for(int m=0;m<4;m++){
        Quote temp=samples[i];
        temp.status=status[i];
        temp.time=q.time;
        desk_draw(m,&temp,(Prefs){b,i%2,2,0});
    }
    setup_draw(&(Hotspot){"AURUM-ABC1","0123456789AB"},false);
    setup_draw(&(Hotspot){0},true);
    for (int m=0;m<4;m++){
        desk_draw(m,&q,(Prefs){0,0,2,0});
        char name[64];
        snprintf(name,sizeof name,"build/p5-mode%d.pbm",m);
        FILE *fp=fopen(name,"wb");
        assert(fp);
        fprintf(fp,"P4\n250 122\n");
        fwrite(frame,1,BYTES,fp);
        fclose(fp);
    }
    puts("PASS P5 settings, modes, digits, status and setup glyphs");
}
