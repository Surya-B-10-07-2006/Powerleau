import React from 'react';
import { ExecutionStageCard } from './ExecutionStageCard';
import { DataFlowConnector } from './DataFlowConnector';
import { ValidationGate } from './ValidationGate';
import { EvidenceEngineStatus } from './EvidenceEngineStatus';
import type { ExecutionStage } from './types';

interface Props {
  stages: ExecutionStage[];
}

export const ExecutionTimeline: React.FC<Props> = ({ stages }) => {
  // stages[0..4] = pre-pipeline (ingestion→semantic)
  // stages[5] = parallel agents
  // stages[6] = validation
  // stages[7] = evidence
  // stages[8] = intelligence ready

  return (
    <div className="flex flex-col gap-0">
      {/* Pre-pipeline stages 0-4 */}
      {stages.slice(0, 5).map((stage, i) => (
        <React.Fragment key={stage.id}>
          <ExecutionStageCard stage={stage} index={i} />
          <DataFlowConnector status={stages[Math.min(i + 1, 4)].status} />
        </React.Fragment>
      ))}

      {/* Parallel agents stage */}
      <ExecutionStageCard stage={stages[5]} index={5} />
      <DataFlowConnector status={stages[6].status} />

      {/* Validation gate */}
      <ValidationGate status={stages[6].status} />
      <DataFlowConnector status={stages[7].status} />

      {/* Evidence engine */}
      <EvidenceEngineStatus status={stages[7].status} />
    </div>
  );
};
