import React, { useState, useMemo } from 'react';
import {
  ReactFlow,
  Controls,
  Background,
  BackgroundVariant,
  MiniMap,
  Node,
  Edge,
  Handle,
  Position,
  useNodesState,
  useEdgesState,
} from '@xyflow/react';
import { Server, Database, Globe, Layers, Cpu, Zap, HardDrive, Shield } from 'lucide-react';

interface ArchitectureGraphProps {
  initialNodes: Node[];
  initialEdges: Edge[];
  onNodeSelect?: (nodeData: any) => void;
}

// Icon mapping per node type
const typeIconMap: Record<string, React.FC<{ className?: string }>> = {
  frontend: Globe,
  service: Server,
  database: Database,
  cache: Zap,
  queue: HardDrive,
  external_api: Cpu,
  other: Shield,
};

// Color accents per service type
const typeAccentMap: Record<string, { border: string; bg: string; text: string; dot: string }> = {
  frontend: { border: 'border-blue-500/50', bg: 'bg-blue-950/40', text: 'text-blue-400', dot: 'bg-blue-400' },
  service: { border: 'border-emerald-500/50', bg: 'bg-emerald-950/40', text: 'text-emerald-400', dot: 'bg-emerald-400' },
  database: { border: 'border-amber-500/50', bg: 'bg-amber-950/40', text: 'text-amber-400', dot: 'bg-amber-400' },
  cache: { border: 'border-pink-500/50', bg: 'bg-pink-950/40', text: 'text-pink-400', dot: 'bg-pink-400' },
  queue: { border: 'border-purple-500/50', bg: 'bg-purple-950/40', text: 'text-purple-400', dot: 'bg-purple-400' },
  external_api: { border: 'border-slate-500/50', bg: 'bg-slate-900/60', text: 'text-slate-400', dot: 'bg-slate-400' },
  other: { border: 'border-cyan-500/50', bg: 'bg-cyan-950/40', text: 'text-cyan-400', dot: 'bg-cyan-400' },
};

// Custom Node Renderer for React Flow
export const CustomServiceNode: React.FC<{ data: any }> = ({ data }) => {
  const serviceType = data.serviceType || 'service';
  const accent = typeAccentMap[serviceType] || typeAccentMap.service;
  const Icon = typeIconMap[serviceType] || Server;

  return (
    <div
      className={`min-w-[210px] rounded-xl p-3.5 shadow-xl transition-all duration-200 border ${accent.border} ${accent.bg} backdrop-blur-md hover:scale-105`}
      style={{
        boxShadow: '0 8px 32px 0 rgba(0, 0, 0, 0.4)',
        background: 'linear-gradient(135deg, rgba(15, 23, 42, 0.95), rgba(30, 41, 59, 0.85))',
      }}
    >
      {/* Top connection handle */}
      <Handle
        type="target"
        position={Position.Top}
        className="!w-3 !h-3 !bg-cyan-400 !border-2 !border-slate-900"
      />

      {/* Header with Type Icon & Label */}
      <div className="flex items-center gap-2 mb-2 pb-2 border-b border-slate-800">
        <div className={`p-1.5 rounded-lg bg-slate-900/80 ${accent.text}`}>
          <Icon className="w-4 h-4" />
        </div>
        <div className="overflow-hidden">
          <span className="font-semibold text-xs text-slate-100 block truncate" title={data.label}>
            {data.label}
          </span>
          <span className="text-[10px] uppercase tracking-wider text-slate-400 font-mono">
            {serviceType}
          </span>
        </div>
      </div>

      {/* Tech & Ports Metadata */}
      <div className="flex items-center justify-between text-[11px] font-mono mt-1">
        <span className={`px-2 py-0.5 rounded-md bg-slate-900/80 font-medium ${accent.text}`}>
          {data.technology || 'Unknown'}
        </span>
        {data.ports && data.ports.length > 0 && (
          <span className="text-slate-400 bg-slate-900/60 px-1.5 py-0.5 rounded text-[10px]">
            :{data.ports[0]}
          </span>
        )}
      </div>

      {/* Bottom connection handle */}
      <Handle
        type="source"
        position={Position.Bottom}
        className="!w-3 !h-3 !bg-cyan-400 !border-2 !border-slate-900"
      />
    </div>
  );
};

export const ArchitectureGraph: React.FC<ArchitectureGraphProps> = ({
  initialNodes,
  initialEdges,
  onNodeSelect,
}) => {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);
  const [selectedNode, setSelectedNode] = useState<any | null>(null);

  // Sync internal state when initialNodes/initialEdges prop updates
  React.useEffect(() => {
    setNodes(initialNodes);
  }, [initialNodes, setNodes]);

  React.useEffect(() => {
    setEdges(initialEdges);
  }, [initialEdges, setEdges]);

  // Register custom node renderers for all schema types
  const nodeTypes = useMemo(
    () => ({
      default: CustomServiceNode,
      service: CustomServiceNode,
      database: CustomServiceNode,
      cache: CustomServiceNode,
      queue: CustomServiceNode,
      frontend: CustomServiceNode,
      external_api: CustomServiceNode,
      other: CustomServiceNode,
    }),
    []
  );

  const handleNodeClick = (_: React.MouseEvent, node: Node) => {
    setSelectedNode(node.data);
    if (onNodeSelect) {
      onNodeSelect(node.data);
    }
  };

  return (
    <div
      className="relative w-full rounded-2xl overflow-hidden border border-slate-800 bg-[#080d1a]"
      style={{ width: '100%', height: '620px' }}
    >
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onNodeClick={handleNodeClick}
        fitView
        fitViewOptions={{ padding: 0.3 }}
      >
        <Background variant={BackgroundVariant.Dots} gap={20} size={1.2} color="#1e293b" />
        <Controls className="!bg-slate-900/90 !border-slate-800 !fill-slate-200 !rounded-lg" />
        <MiniMap
          nodeColor="#3b82f6"
          maskColor="rgba(5, 8, 17, 0.8)"
          className="!bg-slate-950 !border !border-slate-800 !rounded-xl"
        />
      </ReactFlow>

      {/* Selected Node Details Drawer */}
      {selectedNode && (
        <div className="absolute right-4 top-4 w-80 rounded-2xl p-5 shadow-2xl z-20 text-sm bg-slate-900/95 border border-slate-700/80 backdrop-blur-xl">
          <div className="flex items-center justify-between mb-3 pb-2 border-b border-slate-800">
            <span className="font-semibold text-slate-100 flex items-center gap-2">
              <Server className="w-4 h-4 text-emerald-400" />
              {selectedNode.label}
            </span>
            <button
              onClick={() => setSelectedNode(null)}
              className="text-slate-400 hover:text-slate-200 px-1.5 py-0.5 rounded hover:bg-slate-800"
            >
              ✕
            </button>
          </div>
          <div className="space-y-3 text-slate-300">
            <div>
              <span className="text-slate-500 block text-[11px] uppercase tracking-wider font-semibold">Technology</span>
              <span className="font-mono text-emerald-300 font-medium">{selectedNode.technology}</span>
            </div>
            <div>
              <span className="text-slate-500 block text-[11px] uppercase tracking-wider font-semibold">Architecture Tier</span>
              <span className="capitalize">{selectedNode.serviceType || 'Service'}</span>
            </div>
            {selectedNode.ports && selectedNode.ports.length > 0 && (
              <div>
                <span className="text-slate-500 block text-[11px] uppercase tracking-wider font-semibold">Exposed Ports</span>
                <span className="font-mono text-cyan-300">:{selectedNode.ports.join(', :')}</span>
              </div>
            )}
            {selectedNode.endpoints && selectedNode.endpoints.length > 0 && (
              <div>
                <span className="text-slate-500 block text-[11px] uppercase tracking-wider font-semibold">Discovered Endpoints</span>
                <div className="max-h-32 overflow-y-auto font-mono text-xs text-slate-300 space-y-1 mt-1">
                  {selectedNode.endpoints.map((ep: string, idx: number) => (
                    <div key={idx} className="bg-slate-950/80 px-2 py-1 rounded border border-slate-800/60">
                      {ep}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
