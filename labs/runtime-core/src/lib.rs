pub mod config;
pub mod envelope;
pub mod node;
pub mod reorder;
pub mod runtime;

pub use config::{Edge, GraphSpec, NodeSpec};
pub use envelope::Envelope;
pub use node::{FlowError, Node, Registry, Resources};
pub use runtime::{Graph, RunningGraph};

/// 显式注册的语法糖，不进行动态库加载或链接期自动收集。
#[macro_export]
macro_rules! register_node {
    ($registry:expr, $name:expr, $factory:path) => {
        $registry.register($name, $factory)
    };
}
