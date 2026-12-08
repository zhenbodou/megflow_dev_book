// Teaching compile example: release a synchronous guard before an await point.
use std::sync::{Arc, Mutex};

async fn update(shared: Arc<Mutex<usize>>) {
    {
        let mut guard = shared.lock().unwrap();
        *guard += 1;
    }
    std::future::ready(()).await;
}

fn require_send<T: Send>(_: T) {}

fn main() {
    require_send(update(Arc::new(Mutex::new(0))));
    // The Future is type checked, not polled; this is not an async executor demo.
}
