
import { useEffect, useState } from "react";
import {
  Sparkles, Send, CheckCircle2, Circle, ShieldCheck,
  Play, Loader2, AlertCircle, Workflow
} from "lucide-react";
import { api } from "../services/api";

const examples = [
  "Investigate today's failed payments, compare with yesterday and prepare a report",
  "Find today's failed transactions",
  "Analyze payment failure reasons and prepare a report",
];

export default function Workspace() {
  const [objective, setObjective] = useState("");
  const [workflow, setWorkflow] = useState(null);
  const [executionIdempotencyKey, setExecutionIdempotencyKey] = useState(null);
  const [execution, setExecution] = useState(null);
  const [loading, setLoading] = useState("");
  const [error, setError] = useState("");

  const submitIntent = async () => {
    if (objective.trim().length < 5) return;

    setLoading("planning");
    setError("");
    setWorkflow(null);
    setExecution(null);
    setExecutionIdempotencyKey(null);

    try {
      const result = await api.submitIntent(objective);
      setWorkflow(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading("");
    }
  };

  const approveWorkflow = async () => {
    setLoading("approving");
    setError("");

    try {
      const result = await api.approveWorkflow(workflow.workflow_id);
      setWorkflow(old => ({ ...old, status: result.status }));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading("");
    }
  };

  const executeWorkflow = async () => {
    setLoading("executing");
    setError("");

    // Reuse the same key if the previous request needs retrying.
    const key = executionIdempotencyKey || crypto.randomUUID();

    setExecutionIdempotencyKey(key);

    try {
      const result = await api.executeWorkflow(
        workflow.workflow_id,
        key
      );

      setExecution(result);
      setWorkflow(old => ({ ...old, status: result.status }));
    } catch (err) {
      setError(err.message);
      if (err.status === 503) setExecutionIdempotencyKey(null);
    } finally {
      setLoading("");
    }
  };
  useEffect(() => {
    if (!execution?.execution_id || !["queued", "running"].includes(execution.status)) return undefined;

    let cancelled = false;
    const poll = async () => {
      try {
        const latest = await api.getExecution(execution.execution_id);
        if (cancelled) return;
        setExecution(latest);
        if (["completed", "failed", "cancelled"].includes(latest.status)) {
          setWorkflow(old => old ? { ...old, status: latest.status } : old);
          return;
        }
      } catch (err) {
        if (!cancelled) setError(err.message);
      }
      if (!cancelled) pollTimer = window.setTimeout(poll, 1500);
    };
    let pollTimer = window.setTimeout(poll, 800);
    return () => { cancelled = true; window.clearTimeout(pollTimer); };
  }, [execution?.execution_id, execution?.status]);

  const busy = Boolean(loading);

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <div className="flex items-center gap-2 text-violet-400">
          <Sparkles size={17} />
          <span className="text-xs font-semibold uppercase tracking-widest">Intent engine</span>
        </div>
        <h2 className="mt-3 text-2xl font-semibold">What needs to get done?</h2>
        <p className="mt-2 text-sm text-slate-400">
          Describe your business objective. We'll turn it into an executable workflow.
        </p>
      </div>

      <div className="rounded-xl border border-[#303144] bg-[#10131b] p-4 focus-within:border-violet-500/60">
        <textarea
          value={objective}
          onChange={e => setObjective(e.target.value)}
          placeholder="e.g. Investigate today's failed payments, compare with yesterday and prepare a report..."
          rows={5}
          maxLength={2000}
          className="w-full resize-none bg-transparent text-sm leading-7 text-white outline-none placeholder:text-slate-600"
        />
        <div className="flex items-center justify-between border-t border-[#252936] pt-3">
          <span className="text-xs text-slate-500">{objective.length}/2000</span>
          <button
            onClick={submitIntent}
            disabled={busy || objective.trim().length < 5}
            className="inline-flex items-center gap-2 rounded-lg bg-violet-600 px-4 py-2.5 text-xs font-semibold text-white disabled:cursor-not-allowed disabled:opacity-40 hover:bg-violet-500"
          >
            {loading === "planning" ? <Loader2 className="animate-spin" size={15} /> : <Send size={15} />}
            Generate workflow
          </button>
        </div>
      </div>

      {!workflow && !execution && (
        <div>
          <p className="mb-3 text-xs font-medium text-slate-500">TRY AN EXAMPLE</p>
          <div className="space-y-2">
            {examples.map(item => (
              <button
                key={item}
                onClick={() => setObjective(item)}
                className="flex w-full items-center justify-between gap-3 rounded-lg border border-[#252936] bg-[#10131b] p-3 text-left text-xs text-slate-400 hover:border-violet-500/40 hover:text-white"
              >
                {item}
                <Send size={13} className="shrink-0" />
              </button>
            ))}
          </div>
        </div>
      )}

      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-red-500/20 bg-red-500/5 p-4 text-sm text-red-300">
          <AlertCircle size={17} className="mt-0.5 shrink-0" />
          {error}
        </div>
      )}

      {workflow && (
        <section className="space-y-4 rounded-xl border border-[#292d3b] bg-[#10131b] p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Workflow size={18} className="text-violet-400" />
              <h3 className="text-sm font-semibold">Generated workflow</h3>
            </div>
            <span className="rounded-full border border-violet-400/20 bg-violet-400/10 px-3 py-1 text-xs text-violet-300">
              {workflow.status}
            </span>
          </div>

          <p className="text-sm text-slate-400">{objective}</p>

          <div className="space-y-3">
            {workflow.plan.steps.map((step, index) => (
              <div key={step.step} className="flex items-start gap-3 rounded-lg border border-[#252936] p-4">
                <div className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-violet-500/10 text-xs text-violet-300">
                  {index + 1}
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium">{step.description}</p>
                  <p className="mt-1 text-xs text-slate-500">{step.tool}</p>
                  {step.requires_approval && <p className="mt-2 text-[10px] font-medium text-amber-300">External side effect · approval required</p>}
                </div>
                <Circle size={15} className="mt-1 shrink-0 text-slate-600" />
              </div>
            ))}
          </div>

          <div className="flex items-start gap-3 rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-4">
            <ShieldCheck size={19} className="shrink-0 text-emerald-400" />
            <div>
              <p className="text-sm font-medium text-emerald-300">Plan validation passed</p>
              <p className="mt-1 text-xs text-slate-400">
                The generated operations passed the backend tool allowlist check.
              </p>
            </div>
          </div>

          {workflow.status === "pending_approval" && (
            <button
              onClick={approveWorkflow}
              disabled={busy}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-violet-600 py-3 text-sm font-semibold text-white disabled:opacity-50 hover:bg-violet-500"
            >
              {loading === "approving" ? <Loader2 className="animate-spin" size={16} /> : <ShieldCheck size={16} />}
              Approve workflow
            </button>
          )}

          {workflow.status === "approved" && (
            <button
              onClick={executeWorkflow}
              disabled={busy}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-600 py-3 text-sm font-semibold text-white disabled:opacity-50 hover:bg-emerald-500"
            >
              {loading === "executing" ? <Loader2 className="animate-spin" size={16} /> : <Play size={16} />}
              Execute approved workflow
            </button>
          )}

          {workflow.status === "completed" && !execution && (
            <p className="text-sm text-emerald-400">Workflow completed.</p>
          )}
        </section>
      )}

      {execution && (
        <section className="space-y-4 rounded-xl border border-[#292d3b] bg-[#10131b] p-5">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold">Execution results</h3>
            <span className={`text-xs ${execution.status === "completed" ? "text-emerald-400" : ["queued", "running"].includes(execution.status) ? "text-amber-300" : "text-red-400"}`}>
              {execution.status}
            </span>
          </div>

          <p className="text-xs text-slate-500">
            Execution ID: {execution.execution_id}
          </p>

          {(execution.steps?.length ? execution.steps : execution.results || []).map(result => (
            <div key={result.step} className="rounded-lg border border-[#252936] p-4">
              <div className="flex items-center gap-2">
                {result.status === "completed"
                  ? <CheckCircle2 size={16} className="text-emerald-400" />
                  : ["queued", "pending", "running"].includes(result.status)
                    ? <Loader2 size={16} className="animate-spin text-amber-300" />
                    : <AlertCircle size={16} className="text-red-400" />}
                <span className="text-sm font-medium">{result.tool}</span>
                <span className="ml-auto text-xs text-slate-500">{result.status}</span>
              </div>
              {(result.result || result.output || result.error) && <pre className="mt-3 overflow-x-auto whitespace-pre-wrap text-xs leading-5 text-slate-400">{JSON.stringify(result.result ?? result.output ?? result.error, null, 2)}</pre>}
            </div>
          ))}
        </section>
      )}
    </div>
  );
}
