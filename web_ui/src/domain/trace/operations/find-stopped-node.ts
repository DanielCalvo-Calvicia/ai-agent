import type { TraceNode } from '../entities/trace-node';
import type { TraceTree } from '../entities/trace-tree';

// =============================================================================
// FIND STOPPED NODE
// =============================================================================

/** findStoppedNode returns the node where the flow stopped (the highlighted one), or undefined when it did not stop. */
export function findStoppedNode(tree: TraceTree): TraceNode | undefined {
  return search(tree.steps);
}

function search(nodes: readonly TraceNode[]): TraceNode | undefined {
  for (const node of nodes) {
    if (node.highlighted) return node;
    const inside = search(node.children);
    if (inside !== undefined) return inside;
  }
  return undefined;
}
