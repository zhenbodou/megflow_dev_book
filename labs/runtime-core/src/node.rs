use crate::{Envelope, NodeSpec};
use std::collections::HashMap;
use std::future::Future;
use std::pin::Pin;
use std::sync::{
    atomic::{AtomicUsize, Ordering},
    Arc,
};

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct FlowError(pub String);
impl std::fmt::Display for FlowError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.0)
    }
}
impl std::error::Error for FlowError {}

#[derive(Default)]
pub struct Resources {
    pub processed: AtomicUsize,
}

pub type ProcessFuture<'a> =
    Pin<Box<dyn Future<Output = Result<Envelope<i64>, FlowError>> + Send + 'a>>;

pub trait Node: Send {
    fn process(&mut self, input: Envelope<i64>) -> ProcessFuture<'_>;
}

pub type Factory = fn(&NodeSpec, Arc<Resources>) -> Result<Box<dyn Node>, FlowError>;

pub struct Registry {
    factories: HashMap<String, Factory>,
}

impl Default for Registry {
    fn default() -> Self {
        let mut registry = Self {
            factories: HashMap::new(),
        };
        for ty in ["identity", "add", "multiply", "fail"] {
            registry.register(ty, arithmetic_factory).unwrap();
        }
        registry
    }
}

impl Registry {
    pub fn register(&mut self, ty: &str, factory: Factory) -> Result<(), FlowError> {
        if self.factories.contains_key(ty) {
            return Err(FlowError(format!("重复注册节点类型 {ty}")));
        }
        self.factories.insert(ty.into(), factory);
        Ok(())
    }

    pub fn create(
        &self,
        spec: &NodeSpec,
        resources: Arc<Resources>,
    ) -> Result<Box<dyn Node>, FlowError> {
        let factory = self
            .factories
            .get(&spec.ty)
            .ok_or_else(|| FlowError(format!("未知节点类型 {}", spec.ty)))?;
        factory(spec, resources)
    }
}

struct Arithmetic {
    spec: NodeSpec,
    resources: Arc<Resources>,
}

fn arithmetic_factory(
    spec: &NodeSpec,
    resources: Arc<Resources>,
) -> Result<Box<dyn Node>, FlowError> {
    Ok(Box::new(Arithmetic {
        spec: spec.clone(),
        resources,
    }))
}

impl Node for Arithmetic {
    fn process(&mut self, input: Envelope<i64>) -> ProcessFuture<'_> {
        Box::pin(async move {
            if self.spec.delay_ms > 0 {
                tokio::time::sleep(std::time::Duration::from_millis(self.spec.delay_ms)).await;
            }
            let data = match self.spec.ty.as_str() {
                "identity" => Some(input.data),
                "add" => input.data.checked_add(self.spec.value),
                "multiply" => input.data.checked_mul(self.spec.value),
                "fail" => return Err(FlowError("注入的节点错误".into())),
                _ => return Err(FlowError("工厂不支持该类型".into())),
            }
            .ok_or_else(|| FlowError("整数运算溢出".into()))?;
            self.resources.processed.fetch_add(1, Ordering::Relaxed);
            Ok(input.map(|_| data))
        })
    }
}
