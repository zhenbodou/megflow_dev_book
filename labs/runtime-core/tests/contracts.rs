use mini_megflow_runtime::node::ProcessFuture;
use mini_megflow_runtime::{
    Envelope, FlowError, Graph, GraphSpec, Node, NodeSpec, Registry, Resources, RunningGraph,
};
use std::sync::{atomic::Ordering, Arc};
use std::time::Duration;
use tokio::time::timeout;

fn linear() -> GraphSpec {
    GraphSpec::parse(include_str!("../configs/linear.toml")).unwrap()
}

#[test]
fn envelope_preserves_identity_across_type_change() {
    let mut message = Envelope::new(42, 5);
    message.route.push("a".into());
    let result = message.map(|x| x.to_string());
    assert_eq!(
        (result.seq, result.data, result.route),
        (42, "5".into(), vec!["a".into()])
    );
}

#[test]
fn reorder_streams_ready_prefix_and_rejects_gaps_duplicates_and_overflow() {
    use mini_megflow_runtime::reorder::Reorder;
    let mut reorder = Reorder::new(1);
    assert!(reorder.push(Envelope::new(1, 10)).unwrap().is_empty());
    assert!(reorder.push(Envelope::new(2, 20)).is_err());
    assert!(reorder.push(Envelope::new(1, 10)).is_err());
    let ready = reorder.push(Envelope::new(0, 0)).unwrap();
    assert_eq!(ready.iter().map(|m| m.seq).collect::<Vec<_>>(), [0, 1]);
    assert!(reorder.push(Envelope::new(0, 0)).is_err());
    assert!(reorder.push(Envelope::new(u64::MAX, 0)).is_err());
    reorder.finish().unwrap();
    let mut gap = Reorder::new(2);
    gap.push(Envelope::new(1, 1)).unwrap();
    assert!(gap.finish().unwrap_err().0.contains("缺少序号 0"));
}

#[test]
fn rejects_bad_graphs_before_execution() {
    let mut spec = linear();
    spec.capacity = 0;
    assert!(spec.validate().is_err());
    let mut spec = linear();
    spec.nodes.push(spec.nodes[0].clone());
    assert!(spec.validate().is_err());
    let mut spec = linear();
    spec.edges[0].to = "missing".into();
    assert!(spec.validate().is_err());
    let mut spec = linear();
    spec.edges.push(spec.edges[0].clone());
    assert!(spec.validate().is_err());
    let mut spec = linear();
    spec.edges.clear();
    assert!(spec.validate().is_err());
    let mut spec = linear();
    spec.nodes.push(NodeSpec {
        name: "cycle".into(),
        ty: "identity".into(),
        value: 0,
        delay_ms: 0,
    });
    spec.edges.push(mini_megflow_runtime::Edge {
        from: "cycle".into(),
        to: "cycle".into(),
    });
    assert!(spec.validate().unwrap_err().0.contains("环"));
    assert!(GraphSpec::parse("capacity=2\nentry='a'\nexit='a'\nnodes=[]\ntypo=1").is_err());
}

#[tokio::test]
async fn bounded_queue_reports_full_and_drains_after_close() {
    let (tx, mut rx) = tokio::sync::mpsc::channel(1);
    tx.send(10).await.unwrap();
    assert!(matches!(
        tx.try_send(20),
        Err(tokio::sync::mpsc::error::TrySendError::Full(20))
    ));
    drop(tx);
    assert_eq!(rx.recv().await, Some(10));
    assert_eq!(rx.recv().await, None);
}

#[tokio::test]
async fn linear_handles_more_messages_than_capacity_and_empty_input() {
    let results = timeout(
        Duration::from_secs(3),
        Graph::new(linear(), Registry::default())
            .unwrap()
            .run((0..100).collect()),
    )
    .await
    .unwrap()
    .unwrap();
    assert_eq!(results.len(), 100);
    for (seq, message) in results.iter().enumerate() {
        assert_eq!(
            (message.seq, message.data),
            (seq as u64, (seq as i64 + 1) * 2)
        );
        assert_eq!(message.route, ["plus", "double"]);
    }
    assert!(Graph::new(linear(), Registry::default())
        .unwrap()
        .run(vec![])
        .await
        .unwrap()
        .is_empty());
}

#[tokio::test]
async fn diamond_preserves_both_branches_and_shares_resources() {
    let spec = GraphSpec::parse(include_str!("../configs/diamond.toml")).unwrap();
    let graph = Graph::new(spec, Registry::default()).unwrap();
    let resources = graph.resources.clone();
    let mut results = timeout(Duration::from_secs(3), graph.run(vec![1, 2, 3]))
        .await
        .unwrap()
        .unwrap();
    results.sort_by_key(|m| (m.seq, m.data));
    assert_eq!(
        results.iter().map(|m| (m.seq, m.data)).collect::<Vec<_>>(),
        [(0, 2), (0, 11), (1, 4), (1, 12), (2, 6), (2, 13)]
    );
    for message in results {
        assert_eq!(message.route.first().unwrap(), "fork");
        assert_eq!(message.route.last().unwrap(), "merge");
        assert_eq!(message.route.len(), 3);
    }
    assert_eq!(resources.processed.load(Ordering::Relaxed), 15);
}

#[tokio::test]
async fn unknown_type_does_not_start_a_partial_graph() {
    let mut spec = linear();
    spec.nodes[1].ty = "missing".into();
    let result = Graph::new(spec, Registry::default()).unwrap().start();
    assert!(matches!(result, Err(error) if error.0.contains("未知节点类型")));
}

#[tokio::test]
async fn failure_cancels_blocked_upstream_and_returns_root_cause() {
    let mut spec = linear();
    spec.capacity = 1;
    spec.nodes[1].ty = "fail".into();
    let error = timeout(
        Duration::from_secs(3),
        Graph::new(spec, Registry::default())
            .unwrap()
            .run((0..100).collect()),
    )
    .await
    .unwrap()
    .unwrap_err();
    assert!(error.0.contains("节点 double: 注入的节点错误"), "{error}");
}

#[tokio::test]
async fn overflow_is_a_reported_node_failure() {
    let error = Graph::new(linear(), Registry::default())
        .unwrap()
        .run(vec![i64::MAX])
        .await
        .unwrap_err();
    assert!(error.0.contains("溢出"));
}

#[tokio::test]
async fn explicit_cancel_stops_a_graph_waiting_for_input() {
    let RunningGraph {
        input,
        mut output,
        completion,
        cancel,
    } = Graph::new(linear(), Registry::default())
        .unwrap()
        .start()
        .unwrap();
    cancel.send(true).unwrap();
    let error = timeout(Duration::from_secs(3), completion)
        .await
        .unwrap()
        .unwrap()
        .unwrap_err();
    assert_eq!(error.0, "图已取消");
    assert!(output.recv().await.is_none());
    assert!(input.send(Envelope::new(0, 1)).await.is_err());
}

struct PanickingNode;
impl Node for PanickingNode {
    fn process(&mut self, _: Envelope<i64>) -> ProcessFuture<'_> {
        Box::pin(async {
            panic!("教学 panic");
        })
    }
}
fn panic_factory(_: &NodeSpec, _: Arc<Resources>) -> Result<Box<dyn Node>, FlowError> {
    Ok(Box::new(PanickingNode))
}

#[tokio::test]
async fn task_panic_is_reported_and_peers_are_joined() {
    let mut spec = linear();
    spec.nodes[1].ty = "panic".into();
    let mut registry = Registry::default();
    registry.register("panic", panic_factory).unwrap();
    assert!(registry.register("panic", panic_factory).is_err());
    let error = timeout(
        Duration::from_secs(3),
        Graph::new(spec, registry).unwrap().run(vec![1, 2, 3]),
    )
    .await
    .unwrap()
    .unwrap_err();
    assert!(error.0.contains("节点任务异常"));
}
