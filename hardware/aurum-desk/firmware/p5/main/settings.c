#include "desk.h"
#include "cJSON.h"
#include <string.h>

static const struct {const char *name, *sku;} banks[BANKS]={
    {"中信银行",CNCB_SKU},{"工商银行","2005453243"},{"广发银行","2024345112"},
    {"浙商银行","1961543816"},{"兴业银行","2039007297"},{"民生银行","21001001000001"}
};
const char *bank_sku(unsigned i) {return banks[i<BANKS?i:0].sku;}
const char *bank_label(unsigned i) {return banks[i<BANKS?i:0].name;}
bool prefs_ok(Prefs p) {
    return p.bank<BANKS && p.sell<=1 &&
        (p.poll==2 || p.poll==5 || p.poll==10 || p.poll==30 || p.poll==60 || p.poll==300) &&
        (p.rotate==0 || p.rotate==180 || p.rotate==300 || p.rotate==600);
}
static int field(cJSON *obj, const char *name,int max) {
    const cJSON *x=cJSON_GetObjectItemCaseSensitive(obj,name);
    return cJSON_IsNumber(x) && x->valuedouble==x->valueint && x->valueint>=0 && x->valueint<=max
           ? x->valueint : -1;
}
bool parse_settings(const char *body,Submission *out) {
    if(!body || strstr(body,"\\u0000")) return false;
    cJSON *root=cJSON_ParseWithOpts(body,NULL,true);
    if(!cJSON_IsObject(root)) {cJSON_Delete(root);return false;}
    int bank=field(root,"bank",BANKS-1), sell=field(root,"sell",1);
    int poll=field(root,"poll",300), rotate=field(root,"rotate",600), mode=field(root,"mode",3);
    Prefs p={bank,sell,poll,rotate};
    bool ok=bank>=0 && sell>=0 && mode>=0 && poll>0 && rotate>=0 && prefs_ok(p);
#ifdef DESK_P6
    Energy energy={field(root,"supply",2),field(root,"seconds",1800)};
    ok=ok && energy_valid(energy);
#endif
    cJSON *network=cJSON_GetObjectItemCaseSensitive(root,"ssid");
    cJSON *password=cJSON_GetObjectItemCaseSensitive(root,"password");
    const char *ssid=cJSON_GetStringValue(network), *key=cJSON_GetStringValue(password);
    if(network || password)
        ok=ok && ssid && key && strlen(ssid)>0 && strlen(ssid)<=32 && strlen(key)>=8 && strlen(key)<=63;
    if(ok) {
        *out=(Submission){.prefs=p,.mode=mode,.change_wifi=ssid!=NULL};
#ifdef DESK_P6
        out->energy=energy;
#endif
        if(ssid) {
            memcpy(out->wifi.ssid,ssid,strlen(ssid));
            memcpy(out->wifi.password,key,strlen(key));
        }
    }
    if(key) memset(password->valuestring,0,strlen(key));
    cJSON_Delete(root);
    return ok;
}
