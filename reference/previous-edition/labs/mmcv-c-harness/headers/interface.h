#pragma once

#include "common_struct.h"

#ifdef __cplusplus
extern "C" {
#endif // __cplusplus

/**
 * @brief       initialize Framework
 * @param[in]   param //initialize param
 * @return      MMCV_RET_SUCCESS:success, MMCV_RET_FAILURE:failure
 */
MMCV_RET_CODE_E mmcv_init_framework(const MMCV_INIT_PARAM_S *param);

/**
 * @brief       deinitialize Framework //Please make sure mcv_release_stream_handle has
 *              been called to release initialized handle.
 * @return      MMCV_RET_SUCCESS:success, MMCV_RET_FAILURE:failure
 */
MMCV_RET_CODE_E mmcv_deinit_framework(void);

/**
 * @brief       create stream handle
 * @param[in]   handle_param //stream handle param
 * @param[out]  handle // stream handle
 * @return      MMCV_RET_SUCCESS:success,MMCV_RET_FAILURE:failure
 */
MMCV_RET_CODE_E mmcv_create_stream_handle(const MMCV_STREAM_HANDLE_PARAM_S *handle_param,
                                          MMCV_STREAM_HANDLE_T *handle);

/**
 * @brief       release stream handle
 * @param[in]   handle //stream handle
 * @return      MMCV_RET_SUCCESS:success, MMCV_RET_FAILURE:failure
 */
MMCV_RET_CODE_E mmcv_release_stream_handle(MMCV_STREAM_HANDLE_T handle);

/**
 * @brief       flush stream
 * @param[in]   handle //stream handle
 * @return      MMCV_RET_SUCCESS:success, MMCV_RET_FAILURE:failure
 */
MMCV_RET_CODE_E mmcv_stream_flush(MMCV_STREAM_HANDLE_T handle);

/**
 * @brief       set stream config
 * @param[in]   handle //stream handle
 *              config //stream config
 *              size   //stream config size
 * @return      MMCV_RET_SUCCESS:success, MMCV_RET_FAILURE:failure
 */
MMCV_RET_CODE_E mmcv_set_stream_config(MMCV_STREAM_HANDLE_T handle,
                                       const MMCV_META_INFO_S *config,
                                       size_t size);

/**
 * @brief       send stream frame
 * @param[in]   handle //stream handle
 *              frame //video/image frame
 * @return      MMCV_RET_SUCCESS:success, MMCV_RET_FAILURE:failure
 */
MMCV_RET_CODE_E mmcv_send_stream_frame(MMCV_STREAM_HANDLE_T handle, const MMCV_FRAME_S *frame);

/**
 * @brief       analyze single image
 * @param[in]   handle //stream handle
 *              image //image
 * @param[out]  algorithm_result //analyze result
 * @return      MMCV_RET_SUCCESS:success, MMCV_RET_FAILURE:failure
 */
MMCV_RET_CODE_E mmcv_analyze_image(MMCV_STREAM_HANDLE_T handle,
                                   const MMCV_FRAME_S *image,
                                   MMCV_ALGORITHM_RESULT_S **algorithm_result);

/**
 * @brief       get detect result
 * @param[in]   handle //stream handle
 * @param[out]  algorithm_result //algorithm result
 * @param[in]   timedwait_millisecond // >0:timed_wait;   =0: do not wait;   <0: wait forever
 * @return      MMCV_RET_SUCCESS:success, MMCV_RET_FAILURE:end of stream, MMCV_RET_EMPTY_RESULT:result is empty
 */
MMCV_RET_CODE_E mmcv_get_detect_result(MMCV_STREAM_HANDLE_T handle,
                                       MMCV_ALGORITHM_RESULT_S **algorithm_result,
                                       int32_t timedwait_millisecond);

/**
 * @brief       get algorithm result
 * @param[in]   handle //stream handle
 * @param[out]  algorithm_result //algorithm result
 * @param[in]   timedwait_millisecond // >0:timed_wait;   =0: do not wait;   <0: wait forever
 * @return      MMCV_RET_SUCCESS:success, MMCV_RET_FAILURE:end of stream, MMCV_RET_EMPTY_RESULT:result is empty
 */
MMCV_RET_CODE_E mmcv_get_algorithm_result(MMCV_STREAM_HANDLE_T handle,
                                          MMCV_ALGORITHM_RESULT_S **algorithm_result,
                                          int32_t timedwait_millisecond);

/**
 * @brief       register detect result callback
 * @param[in]   handle //stream handle
 *              callback //result callback func
 *              user_data //user data
 * @return      MMCV_RET_SUCCESS:success, MMCV_RET_FAILURE:failure
 */
MMCV_RET_CODE_E mmcv_register_detect_result_callback(MMCV_STREAM_HANDLE_T handle,
                                                     MMCV_ALGORITHM_RESULT_CALLBACK callback,
                                                     void *user_data);

/**
 * @brief       register algorithm result callback
 * @param[in]   handle //stream handle
 *              callback //result callback func
 *              user_data //user data
 * @return      MMCV_RET_SUCCESS:success, MMCV_RET_FAILURE:failure
 */
MMCV_RET_CODE_E mmcv_register_algorithm_result_callback(MMCV_STREAM_HANDLE_T handle,
                                                        MMCV_ALGORITHM_RESULT_CALLBACK callback,
                                                        void *user_data);

/**
 * @brief       free algorithm result
 * @param[in]   algorithm_result //algorithm_result
 * @return      MMCV_RET_SUCCESS:success,MMCV_RET_FAILURE:failure
 */
MMCV_RET_CODE_E mmcv_release_algorithm_result(MMCV_ALGORITHM_RESULT_S *algorithm_result);

#ifdef __cplusplus
} // extern "C"
#endif // __cplusplus
