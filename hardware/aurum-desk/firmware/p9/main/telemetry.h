#pragma once
#include "market.h"
#include <stddef.h>
void telemetry_update(const Snapshot *q);
void telemetry_info(char *out,size_t n);
void telemetry_panel(char *out,size_t n);
void telemetry_busy(bool busy);
void telemetry_fault(void);
void telemetry_painted(const Snapshot *s,unsigned bank,unsigned sell,unsigned mode,bool live,
                       unsigned streak,unsigned kind,unsigned ms,int64_t rest);
void telemetry_rest(int64_t until);
bool telemetry_power_ok(void);
void bench_live(bool enabled);
unsigned effective_poll(void);
