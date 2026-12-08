// INTENTIONALLY DOES NOT COMPILE. A MutexGuard survives an await point.
use std::sync::{Arc, Mutex};

async fn update(shared: Arc<Mutex<usize>>) {
    let mut guard = shared.lock().unwrap();
    *guard += 1;
    std::future::ready(()).await;
    drop(guard);
}

fn require_send<T: Send>(_: T) {}

fn main() {
    require_send(update(Arc::new(Mutex::new(0))));
}
