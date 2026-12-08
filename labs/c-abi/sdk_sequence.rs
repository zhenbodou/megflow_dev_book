//! Owned input copies; callback borrows result only during call. Teaching API, NOT MMCV ABI.
use std::{sync::mpsc::{sync_channel, SyncSender, TrySendError}, thread::{self,JoinHandle}};
#[repr(C)] pub struct ResultRecord { pub sequence:u64, pub sum:u64 }
pub type Callback = extern "C" fn(*const ResultRecord,*mut std::ffi::c_void);
pub struct Session { last_sequence:Option<u64>, tx:Option<SyncSender<(u64,Vec<u8>)>>, worker:Option<JoinHandle<()>> }
#[no_mangle]
pub extern "C" fn lesson_create(callback:Option<Callback>, user:*mut std::ffi::c_void)->*mut Session {
    let Some(callback)=callback else {return std::ptr::null_mut()};
    let user=user as usize;
    let(tx,rx)=sync_channel::<(u64,Vec<u8>)>(2);
    let worker=thread::spawn(move || {
        for(sequence,data)in rx {
            let result=ResultRecord{sequence,sum:data.iter().map(|v|u64::from(*v)).sum()};
            callback(&result,user as *mut std::ffi::c_void);
        }
    });
    Box::into_raw(Box::new(Session{last_sequence:None,tx:Some(tx),worker:Some(worker)}))
}
/// Caller owns a live handle and readable data[0..len]. No concurrent control calls allowed.
#[no_mangle]
pub unsafe extern "C" fn lesson_send(handle:*mut Session,data:*const u8,len:usize,sequence:u64)->i32 {
    if handle.is_null() || data.is_null() || len==0 || len>1_048_576 {return -1;}
    let session=&mut *handle;
    let Some(tx)=&session.tx else{return -2};
    if session.last_sequence.is_some_and(|previous| sequence<=previous){return -4;}
    let copy=std::slice::from_raw_parts(data,len).to_vec();
    match tx.try_send((sequence,copy)) {Ok(())=>{session.last_sequence=Some(sequence);0},Err(TrySendError::Full(_))=>1,Err(_)=>-2}
}
/// Drain callbacks and join; cannot be called inside the callback. Idempotent on live handle.
#[no_mangle]
pub unsafe extern "C" fn lesson_flush(handle:*mut Session)->i32 {
    if handle.is_null(){return -1;}
    let session=&mut *handle;
    session.tx.take();
    if let Some(worker)=session.worker.take(){if worker.join().is_err(){return -3;}}
    0
}
/// Once only. Result pointers must not be retained, user must live until this returns.
#[no_mangle]
pub unsafe extern "C" fn lesson_release(handle:*mut Session)->i32 {
    if handle.is_null(){return -1;}
    let result=lesson_flush(handle);drop(Box::from_raw(handle));result
}
