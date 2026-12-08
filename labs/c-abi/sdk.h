#ifndef LESSON_SDK_H
#define LESSON_SDK_H
#include <stddef.h>
#include <stdint.h>
typedef struct Session Session;
typedef struct { uint64_t sequence; uint64_t sum; } ResultRecord;
typedef void (*Callback)(const ResultRecord*,void*);
Session* lesson_create(Callback,void*);
int32_t lesson_send(Session*,const uint8_t*,size_t,uint64_t);
int32_t lesson_flush(Session*);
int32_t lesson_release(Session*);
#endif
