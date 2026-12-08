#include "sdk.h"
#include <assert.h>
#include <stdio.h>
static void result(const ResultRecord *r,void *user) {
    unsigned *count=user;
    assert(r->sequence==42 && r->sum==6); ++*count;
}
int main(void) {
    unsigned count=0;
    assert(lesson_create(NULL,NULL)==NULL);
    assert(lesson_send(NULL,NULL,0,0)==-1);
    Session *s=lesson_create(result,&count);assert(s);
    uint8_t bytes[]={1,2,3};
    assert(lesson_send(s,bytes,sizeof bytes,42)==0);
    assert(lesson_send(s,bytes,sizeof bytes,42)==-4);
    assert(lesson_send(s,bytes,sizeof bytes,41)==-4);
    bytes[0]=99; /* Send copied input: callback must still see sum 6. */
    assert(lesson_flush(s)==0);assert(count==1);
    assert(lesson_flush(s)==0);
    assert(lesson_send(s,bytes,sizeof bytes,43)==-2);
    assert(lesson_release(s)==0);
    puts("copied input; callback drained; count=1; closed send rejected");
    return 0;
}
