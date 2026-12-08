#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef void *MMCV_STREAM_HANDLE_T;

typedef enum MMCV_RET_CODE_ENUM {
    MMCV_RET_SUCCESS = 0,
    MMCV_RET_FAILURE,
    MMCV_RET_MEM_BAD_ALLOC,
    MMCV_RET_INVALID_ARG,
    MMCV_RET_INVALID_HANDLE,
    MMCV_RET_INTERNAL_ERROR,
    MMCV_RET_UNSPECIFIED,
    MMCV_RET_EMPTY_RESULT = 100,
} MMCV_RET_CODE_E;

typedef struct {
    char* type;
    char* value;
} MMCV_META_INFO_S;

typedef struct {
    char *package_path;
    char *deployment_path;
    bool inplace; // if inplace == true; Read data in place as much as possible
                  // else; Read data from deployment path
} MMCV_INIT_PARAM_S;

typedef struct {
    char *pipline_name;
    MMCV_META_INFO_S* meta_info;
    size_t meta_info_size;
} MMCV_STREAM_HANDLE_PARAM_S;

typedef enum MMCV_PIXEL_FORMAT_ENUM {
    MMCV_PIXEL_FORMAT_UNKNOWN,
    MMCV_PIXEL_FORMAT_GRAY,
    MMCV_PIXEL_FORMAT_NV12,
    MMCV_PIXEL_FORMAT_NV21,
    MMCV_PIXEL_FORMAT_BGR,
    MMCV_PIXEL_FORMAT_RGB,
} MMCV_PIXEL_FORMAT_E;

typedef enum MMCV_IMAGE_FORMAT_ENUM {
    MMCV_IMAGE_FORMAT_RAW,
    MMCV_IMAGE_FORMAT_PACKET_H264,
    MMCV_IMAGE_FORMAT_PACKET_H265,
    MMCV_IMAGE_FORMAT_JPEG,
} MMCV_IMAGE_FORMAT_E;

typedef struct {
    size_t width;
    size_t height;
    size_t stride;
    size_t nbytes;
    uint64_t phy_addr; // phy_addr==0: host data
                       // phy_addr!=0: device data
    void *vir_addr;
    MMCV_PIXEL_FORMAT_E pixel_format;
    MMCV_IMAGE_FORMAT_E image_format;
} MMCV_IMAGE_S;

typedef struct {
    char* uri;
    MMCV_IMAGE_S image;
} MMCV_URI_IMAGE_S;

typedef struct {
    size_t frame_id;
    MMCV_IMAGE_S image;
    MMCV_META_INFO_S* meta_info;
    size_t meta_info_size;
    void *user_data;
    size_t usr_frame_id;
} MMCV_FRAME_S;

typedef struct {
    char *type;
    char *data_ptr;
    size_t data_size;
} MMCV_FEATURE_S;

typedef struct {
    float x;
    float y;
} MMCV_POINT2f_S;

typedef struct {
    MMCV_POINT2f_S left_top;
    MMCV_POINT2f_S right_top;
    MMCV_POINT2f_S left_bottom;
    MMCV_POINT2f_S right_bottom;
} MMCV_RECT4f_S;

typedef enum MMCV_TRACK_STATUS_ENUM {
    MMCV_TRACK_STATUS_NEW = 0x00,    // TRACK new
    MMCV_TRACK_STATUS_UPDATE,        // TRACK need to be updated
    MMCV_TRACK_STATUS_DIE,           // TRACK died
    MMCV_TRACK_STATUS_FILTERD,
    MMCV_TRACK_STATUS_SELECT,    // SELECT track
    MMCV_TRACK_STATUS_MAX,
} MMCV_TRACK_STATUS_E;

typedef struct {
    float pitch;
    float yaw;
    float roll;
    float blur;
} MMCV_POSE_BLUR_S;

typedef struct
{
    char *bind_type;   // object type of binding
    size_t track_id; // track_id of binding
} MMCV_OBJECT_BINDING_S;

typedef struct {
    char *object_category;
    size_t frame_id;
    MMCV_RECT4f_S detect_rect;
    float detect_score;
    size_t track_id;
    MMCV_TRACK_STATUS_E track_state;    // track_state is an emun of MCV_TRACK_STATUS_E for a track
    float quality_score;                  // confidence score. Quality score.
    MMCV_POSE_BLUR_S face_pose_blur;    // only for face

    // feature result
    size_t feature_list_size;
    MMCV_FEATURE_S *feature_list;

    // other kind result, data transmission
    size_t meta_info_size;
    MMCV_META_INFO_S *meta_info;
    size_t object_bind_size;
    MMCV_OBJECT_BINDING_S *object_bind; // object binding
    char reserve[48];
} MMCV_OBJECT_ITEM_S;

typedef struct {
    size_t frame_id;
    MMCV_META_INFO_S* meta_info;
    size_t meta_info_size;
    MMCV_URI_IMAGE_S* images; // storge image data
    size_t images_size;
	MMCV_OBJECT_ITEM_S * objects;
    size_t objects_size;
    void *user_data;
} MMCV_ALGORITHM_RESULT_S;

typedef void (*MMCV_ALGORITHM_RESULT_CALLBACK)(MMCV_STREAM_HANDLE_T handle,
                                               MMCV_ALGORITHM_RESULT_S *algorithm_result,
                                               void *user_data);
