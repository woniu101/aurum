#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
enum Supply { USB_ON, SAVER, C1_AUTO };
typedef struct {uint16_t supply,seconds;} Energy;
enum Failure { NORMAL, AUTH, MISSING, TIMEOUT, STORAGE };
bool energy_valid(Energy p);
bool saver(Energy p,bool external);
unsigned backoff(unsigned attempt);
size_t dns_reply(uint8_t *packet,size_t n,size_t capacity);
