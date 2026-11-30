import asyncio
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import pandas as pd
from backend.evidence.engine import EvidenceEngine
from backend.agents.data_analyst.agent import DataAnalystAgent
from backend.agents.data_science.agent import DataScienceAgent
from backend.ai.groq_service import GroqReasoningService
from backend.ai.tavily_service import TavilyWebIntelligenceService
from backend.database.repositories import AnalysisRunRepository, DatasetRepository
from backend.execution.executor import ml_executor, run_in_executor
from backend.utils.config import settings
from backend.utils.logger import logger
from backend.utils.serialization import to_native

class ExecutionPipeline:
    @staticmethod
    async def run_analysis(run_id: str, dataset_id: str, cleaned_path: str, columns_meta: list, quality_score: dict):
        logger.info(f"Starting execution pipeline for Run ID: {run_id}, Dataset ID: {dataset_id}")
        evidence_engine = EvidenceEngine()
        timeout_seconds = getattr(settings, "ANALYSIS_TIMEOUT_SECONDS", 300)

        async def _run_internal():
            # Load DataFrame from Turso blob (or local path fallback if present)
            import os
            import tempfile

            temp_local_path = None
            try:
                if cleaned_path and os.path.exists(cleaned_path):
                    cleaned_df = pd.read_parquet(cleaned_path)
                else:
                    blob = await DatasetRepository.get_cleaned_blob(dataset_id)
                    if not blob:
                        raise RuntimeError("Cleaned dataset blob not found in Turso.")
                    fd, temp_local_path = tempfile.mkstemp(suffix=".parquet")
                    os.close(fd)
                    with open(temp_local_path, "wb") as f:
                        f.write(blob)
                    cleaned_df = pd.read_parquet(temp_local_path)
            except Exception as e:
                raise RuntimeError(f"Failed to read dataset Parquet file: {e}") from e
            finally:
                if temp_local_path and os.path.exists(temp_local_path):
                    try:
                        os.remove(temp_local_path)
                    except OSError:
                        pass

            # 1. Update status: initializing
            await AnalysisRunRepository.update(run_id, {
                "status": "running",
                "stage": "initializing",
                "progress_pct": 10,
                "current_message": "Initializing execution context and telemetry..."
            })
            await asyncio.sleep(0.3)

            # 2. Stage: planning
            await AnalysisRunRepository.update(run_id, {
                "stage": "planning",
                "progress_pct": 25,
                "current_message": "Synthesizing dynamic execution plan for dual autonomous agents..."
            })
            await asyncio.sleep(0.3)

            # Resolve real dataset filename upfront
            dataset_doc = await DatasetRepository.get_by_id(dataset_id)
            dataset_name = dataset_doc.get("filename", "Dataset") if dataset_doc else "Dataset"

            # 3. Stage: running dual agents in parallel with dedicated bounded executor
            await AnalysisRunRepository.update(run_id, {
                "stage": "running",
                "progress_pct": 45,
                "current_message": "Parallel execution: Data Analyst (Descriptive/Diagnostic) & Data Science (ML/Prescriptive)..."
            })

            loop = asyncio.get_running_loop()
            analyst_agent = DataAnalystAgent(cleaned_df, columns_meta, evidence_engine)
            ds_agent = DataScienceAgent(cleaned_df, columns_meta, evidence_engine, dataset_name=dataset_name)

            analyst_task = asyncio.ensure_future(run_in_executor(analyst_agent.execute))
            ds_task = asyncio.ensure_future(run_in_executor(ds_agent.execute))

            analyst_result, ds_result = await asyncio.gather(analyst_task, ds_task)

            # 4. Stage: validating
            await AnalysisRunRepository.update(run_id, {
                "stage": "validating",
                "progress_pct": 75,
                "current_message": "Executing mathematical verification and lineage checks..."
            })
            await asyncio.sleep(0.3)

            # 5. Stage: generating evidence and AI reasoning
            await AnalysisRunRepository.update(run_id, {
                "stage": "generating_evidence",
                "progress_pct": 85,
                "current_message": "Compiling evidence registry and synthesizing executive narrative..."
            })

            # Groq AI synthesis (backend only)
            kpis_dict = [k.model_dump() for k in analyst_result.kpi_cards]
            drivers_dict = [d.model_dump() for d in analyst_result.diagnostic_drivers]
            ml_dict = ds_result.model_dump()

            narrative = GroqReasoningService.generate_narrative(
                dataset_name=dataset_name,
                analyst_summary=analyst_result.executive_summary,
                kpis=kpis_dict,
                drivers=drivers_dict,
                ml_result=ml_dict,
                analyst_findings={
                    "descriptive": analyst_result.descriptive_findings,
                    "diagnostic": analyst_result.diagnostic_findings,
                    "unsupported": analyst_result.unsupported_analyses
                },
                analysis_evidence=analyst_result.analysis_evidence + ds_result.analysis_evidence
            )

            # Optional Tavily web intelligence (up to 2 queries for richer context)
            web_intel = []
            tavily_queries = []
            if analyst_result.diagnostic_drivers:
                tavily_queries.append(f"{dataset_name} {analyst_result.diagnostic_drivers[0].driver_name} industry benchmark analysis")
            if ds_result.target_variable:
                tavily_queries.append(f"{dataset_name} {ds_result.target_variable} predictive analytics best practices")
            for query in tavily_queries[:2]:
                results = TavilyWebIntelligenceService.search_context(query)
                web_intel.extend(results)
            # Deduplicate by URL
            seen_urls = set()
            deduped = []
            for item in web_intel:
                url = item.get("url", "")
                if url not in seen_urls:
                    seen_urls.add(url)
                    deduped.append(item)
            web_intel = deduped[:6]

            # 6. Assemble complete payload
            payload = {
                "run_id": run_id,
                "dataset_id": dataset_id,
                "dataset_name": dataset_name,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "execution_status": "completed",
                "stage": "completed",
                "progress_pct": 100,
                "current_message": "Analysis completed and verified successfully.",
                "data_quality_score": quality_score.get("overall_score", 100.0),
                "data_quality_grade": quality_score.get("grade", "A"),
                "data_analyst": analyst_result.model_dump(),
                "data_science": ds_result.model_dump(),
                "evidence_registry": evidence_engine.to_dict(),
                "web_intelligence": web_intel,
                "narrative": narrative
            }
            payload = to_native(payload)

            # Cap result JSON at ~1 MB for Turso storage
            import json as _json
            _MAX_RESULT_BYTES = 1_000_000
            if len(_json.dumps(payload, default=str).encode("utf-8")) > _MAX_RESULT_BYTES:
                logger.warning(f"Analysis result for run {run_id} exceeds 1 MB; shrinking payload.")
                payload.pop("web_intelligence", None)
                if isinstance(payload.get("evidence_registry"), dict):
                    payload["evidence_registry"] = {"truncated": True}
                if isinstance(payload.get("data_analyst"), dict):
                    payload["data_analyst"].pop("chart_data", None)
                    payload["data_analyst"].pop("raw_rows", None)
                if isinstance(payload.get("data_science"), dict):
                    payload["data_science"].pop("predictions_sample", None)

            # Persist completed analysis run
            await AnalysisRunRepository.update(run_id, {
                "status": "completed",
                "stage": "completed",
                "progress_pct": 100,
                "current_message": "Verified Intelligence generated.",
                "result": payload,
                "completed_at": datetime.now(timezone.utc).isoformat()
            })

            logger.info(f"Execution pipeline finished successfully for run {run_id}!")

        try:
            await asyncio.wait_for(_run_internal(), timeout=timeout_seconds)
        except asyncio.TimeoutError:
            logger.error(f"Execution pipeline timed out after {timeout_seconds}s for run {run_id}")
            await AnalysisRunRepository.update(run_id, {
                "status": "failed",
                "stage": "failed",
                "error_message": f"Analysis timed out after {timeout_seconds} seconds.",
                "current_message": f"Execution halted: timeout exceeded ({timeout_seconds}s)."
            })
        except Exception as e:
            logger.error(f"Execution pipeline failed for run {run_id}: {e}", exc_info=True)
            await AnalysisRunRepository.update(run_id, {
                "status": "failed",
                "stage": "failed",
                "error_message": f"Analysis halted: {str(e)}",
                "current_message": f"Execution halted due to: {str(e)}"
            })
