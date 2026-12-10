use crate::FlowError;
use serde::Deserialize;
use std::collections::{HashMap, HashSet, VecDeque};

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct NodeSpec {
    pub name: String,
    pub ty: String,
    #[serde(default)]
    pub value: i64,
    #[serde(default)]
    pub delay_ms: u64,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Edge {
    pub from: String,
    pub to: String,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct GraphSpec {
    pub capacity: usize,
    pub entry: String,
    pub exit: String,
    pub nodes: Vec<NodeSpec>,
    #[serde(default)]
    pub edges: Vec<Edge>,
}

impl GraphSpec {
    pub fn parse(text: &str) -> Result<Self, FlowError> {
        let spec: Self = toml::from_str(text).map_err(|e| FlowError(e.to_string()))?;
        spec.validate()?;
        Ok(spec)
    }

    pub fn validate(&self) -> Result<(), FlowError> {
        let invalid = |message: &str| Err(FlowError(message.into()));
        if self.capacity == 0 {
            return invalid("capacity 必须大于 0");
        }
        let ids: HashSet<_> = self.nodes.iter().map(|n| n.name.as_str()).collect();
        if ids.len() != self.nodes.len() || ids.contains("") {
            return invalid("节点名称必须非空且唯一");
        }
        if !ids.contains(self.entry.as_str()) || !ids.contains(self.exit.as_str()) {
            return invalid("entry/exit 必须指向已声明节点");
        }
        let mut incoming: HashMap<&str, usize> = ids.iter().map(|&id| (id, 0)).collect();
        let mut outgoing: HashMap<&str, Vec<&str>> = ids.iter().map(|&id| (id, vec![])).collect();
        let mut unique_edges = HashSet::new();
        for edge in &self.edges {
            if !ids.contains(edge.from.as_str()) || !ids.contains(edge.to.as_str()) {
                return invalid("边引用了不存在的节点");
            }
            if !unique_edges.insert((&edge.from, &edge.to)) {
                return invalid("不允许重复边");
            }
            *incoming.get_mut(edge.to.as_str()).unwrap() += 1;
            outgoing.get_mut(edge.from.as_str()).unwrap().push(&edge.to);
        }
        // 本教程限定一个外部入口和一个外部出口。
        for &id in &ids {
            if (incoming[id] == 0) != (id == self.entry) {
                return invalid("每个非 entry 节点必须有上游，entry 不得有上游");
            }
            if outgoing[id].is_empty() != (id == self.exit) {
                return invalid("每个非 exit 节点必须有下游，exit 不得有下游");
            }
        }
        // Kahn 算法：逐个删除入度为 0 的节点，检查是否还有环。
        let mut ready = VecDeque::from([self.entry.as_str()]);
        let mut visited = 0;
        while let Some(id) = ready.pop_front() {
            visited += 1;
            for &next in &outgoing[id] {
                let degree = incoming.get_mut(next).unwrap();
                *degree -= 1;
                if *degree == 0 {
                    ready.push_back(next);
                }
            }
        }
        if visited != ids.len() {
            return invalid("图包含环或不可达节点");
        }
        Ok(())
    }
}
