/* SOLUTION STUB — flush drains the queued result; release also drains defensively. */
#include "interface.h"

#include <stdlib.h>

typedef struct {
    int magic;
    MMCV_ALGORITHM_RESULT_CALLBACK callback;
    void *registered_user_data;
    MMCV_ALGORITHM_RESULT_S *pending;
} lab_stream_t;

static int g_initialized = 0;

static void drain(lab_stream_t *stream) {
    if (stream->pending == NULL) return;
    MMCV_ALGORITHM_RESULT_S *result = stream->pending;
    stream->pending = NULL;
    if (stream->callback != NULL) {
        /* Ownership transfers to the callback, which must release the snapshot. */
        stream->callback((MMCV_STREAM_HANDLE_T)stream, result,
                         stream->registered_user_data);
    } else {
        free(result);
    }
}

MMCV_RET_CODE_E mmcv_init_framework(const MMCV_INIT_PARAM_S *param) {
    if (param == NULL) return MMCV_RET_INVALID_ARG;
    g_initialized = 1;
    return MMCV_RET_SUCCESS;
}

MMCV_RET_CODE_E mmcv_deinit_framework(void) {
    g_initialized = 0;
    return MMCV_RET_SUCCESS;
}

MMCV_RET_CODE_E mmcv_create_stream_handle(const MMCV_STREAM_HANDLE_PARAM_S *param,
                                          MMCV_STREAM_HANDLE_T *handle) {
    if (!g_initialized || param == NULL || handle == NULL) return MMCV_RET_INVALID_ARG;
    lab_stream_t *stream = (lab_stream_t *)calloc(1, sizeof(*stream));
    if (stream == NULL) return MMCV_RET_MEM_BAD_ALLOC;
    stream->magic = 0x4d4d4356;
    *handle = (MMCV_STREAM_HANDLE_T)stream;
    return MMCV_RET_SUCCESS;
}

MMCV_RET_CODE_E mmcv_release_stream_handle(MMCV_STREAM_HANDLE_T handle) {
    lab_stream_t *stream = (lab_stream_t *)handle;
    if (stream == NULL || stream->magic != 0x4d4d4356) return MMCV_RET_INVALID_HANDLE;
    drain(stream);
    stream->magic = 0;
    free(stream);
    return MMCV_RET_SUCCESS;
}

MMCV_RET_CODE_E mmcv_stream_flush(MMCV_STREAM_HANDLE_T handle) {
    lab_stream_t *stream = (lab_stream_t *)handle;
    if (stream == NULL || stream->magic != 0x4d4d4356) return MMCV_RET_INVALID_HANDLE;
    drain(stream);
    return MMCV_RET_SUCCESS;
}

MMCV_RET_CODE_E mmcv_set_stream_config(MMCV_STREAM_HANDLE_T handle,
                                       const MMCV_META_INFO_S *config, size_t size) {
    (void)config;
    (void)size;
    lab_stream_t *stream = (lab_stream_t *)handle;
    return (stream != NULL && stream->magic == 0x4d4d4356) ? MMCV_RET_SUCCESS
                                                           : MMCV_RET_INVALID_HANDLE;
}

MMCV_RET_CODE_E mmcv_send_stream_frame(MMCV_STREAM_HANDLE_T handle,
                                       const MMCV_FRAME_S *frame) {
    lab_stream_t *stream = (lab_stream_t *)handle;
    if (stream == NULL || stream->magic != 0x4d4d4356 || frame == NULL) {
        return MMCV_RET_INVALID_ARG;
    }
    free(stream->pending);
    stream->pending = (MMCV_ALGORITHM_RESULT_S *)calloc(1, sizeof(*stream->pending));
    if (stream->pending == NULL) return MMCV_RET_MEM_BAD_ALLOC;
    stream->pending->frame_id = frame->frame_id;
    stream->pending->user_data = frame->user_data;
    return MMCV_RET_SUCCESS;
}

MMCV_RET_CODE_E mmcv_analyze_image(MMCV_STREAM_HANDLE_T handle,
                                   const MMCV_FRAME_S *image,
                                   MMCV_ALGORITHM_RESULT_S **algorithm_result) {
    (void)handle;
    (void)image;
    (void)algorithm_result;
    return MMCV_RET_FAILURE;
}

MMCV_RET_CODE_E mmcv_get_detect_result(MMCV_STREAM_HANDLE_T handle,
                                       MMCV_ALGORITHM_RESULT_S **algorithm_result,
                                       int32_t timedwait_millisecond) {
    (void)handle;
    (void)algorithm_result;
    (void)timedwait_millisecond;
    return MMCV_RET_EMPTY_RESULT;
}

MMCV_RET_CODE_E mmcv_get_algorithm_result(MMCV_STREAM_HANDLE_T handle,
                                          MMCV_ALGORITHM_RESULT_S **algorithm_result,
                                          int32_t timedwait_millisecond) {
    (void)handle;
    (void)algorithm_result;
    (void)timedwait_millisecond;
    return MMCV_RET_EMPTY_RESULT;
}

MMCV_RET_CODE_E mmcv_register_detect_result_callback(MMCV_STREAM_HANDLE_T handle,
                                                     MMCV_ALGORITHM_RESULT_CALLBACK callback,
                                                     void *user_data) {
    (void)callback;
    (void)user_data;
    lab_stream_t *stream = (lab_stream_t *)handle;
    return (stream != NULL && stream->magic == 0x4d4d4356) ? MMCV_RET_SUCCESS
                                                           : MMCV_RET_INVALID_HANDLE;
}

MMCV_RET_CODE_E mmcv_register_algorithm_result_callback(MMCV_STREAM_HANDLE_T handle,
                                                        MMCV_ALGORITHM_RESULT_CALLBACK callback,
                                                        void *user_data) {
    lab_stream_t *stream = (lab_stream_t *)handle;
    if (stream == NULL || stream->magic != 0x4d4d4356) return MMCV_RET_INVALID_HANDLE;
    stream->callback = callback;
    stream->registered_user_data = user_data;
    return MMCV_RET_SUCCESS;
}

MMCV_RET_CODE_E mmcv_release_algorithm_result(MMCV_ALGORITHM_RESULT_S *algorithm_result) {
    free(algorithm_result);
    return MMCV_RET_SUCCESS;
}
