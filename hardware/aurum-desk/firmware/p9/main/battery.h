#pragma once
// Provisional single-cell voltage curve, not a coulomb counter.
// Only used when external power is absent and a calibrated reading is plausible.
static inline int battery_percent(int mv) {
    static const int curve[][2]={{3000,0},{3400,5},{3600,15},{3700,30},{3800,50},{3900,70},{4050,90},{4200,100}};
    if(mv<2800 || mv>4300) return -1;
    if(mv<=curve[0][0]) return 0;
    for(int i=1;i<8;i++) {
        if(mv<=curve[i][0]) {
            int span=curve[i][0]-curve[i-1][0];
            int rise=(mv-curve[i-1][0])*(curve[i][1]-curve[i-1][1]);
            return curve[i-1][1]+(rise+span/2)/span;
        }
    }
    return 100;
}
