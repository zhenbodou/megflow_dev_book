/* Real C API signatures from the copied MMCV headers; the library is a teaching stub. */
#include "interface.h"

#include <stdint.h>
#include <stdio.h>

static int g_callback_count = 0;
static void *g_expected_user = (void *)(uintptr_t)0x1234;

static void on_algorithm_result(MMCV_STREAM_HANDLE_T handle,
                                MMCV_ALGORITHM_RESULT_S *result,
                                void *user_data) {
    (void)handle;
    if (user_data == g_expected_user && result != NULL && result->frame_id == 7) {
        g_callback_count++;
    }
    /* The caller owns the snapshot and must release it, including in a callback. */
    mmcv_release_algorithm_result(result);
}

int main(void) {
    MMCV_INIT_PARAM_S init = {0};
    init.package_path = (char *)"lab.pkg";
    init.deployment_path = (char *)"lab-deployment";
    init.inplace = false;
    if (mmcv_init_framework(&init) != MMCV_RET_SUCCESS) {
        fprintf(stderr, "init failed\n");
        return 2;
    }

    MMCV_STREAM_HANDLE_T handle = NULL;
    MMCV_STREAM_HANDLE_PARAM_S param = {0};
    param.pipline_name = (char *)"lab_pipeline";
    if (mmcv_create_stream_handle(&param, &handle) != MMCV_RET_SUCCESS || handle == NULL) {
        fprintf(stderr, "create failed\n");
        return 3;
    }
    if (mmcv_register_algorithm_result_callback(handle, on_algorithm_result,
                                                g_expected_user) != MMCV_RET_SUCCESS) {
        fprintf(stderr, "register failed\n");
        return 4;
    }

    MMCV_FRAME_S frame = {0};
    frame.frame_id = 7;
    frame.user_data = g_expected_user;
    if (mmcv_send_stream_frame(handle, &frame) != MMCV_RET_SUCCESS) {
        fprintf(stderr, "send failed\n");
        return 5;
    }

    /* flush should deliver the queued snapshot before release. */
    if (mmcv_stream_flush(handle) != MMCV_RET_SUCCESS) {
        fprintf(stderr, "flush failed\n");
        return 6;
    }
    if (mmcv_release_stream_handle(handle) != MMCV_RET_SUCCESS) {
        fprintf(stderr, "release failed\n");
        return 7;
    }
    if (mmcv_deinit_framework() != MMCV_RET_SUCCESS) {
        fprintf(stderr, "deinit failed\n");
        return 8;
    }

    printf("callbacks=%d\n", g_callback_count);
    return g_callback_count == 1 ? 0 : 1;
}
