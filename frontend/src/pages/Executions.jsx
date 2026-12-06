
import { useEffect, useState } from "react";
import { Search, RefreshCw, Activity, AlertCircle } from "lucide-react";
import { api } from "../services/api";

export default function Executions() {
  const [id, setId] = useState("1");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!data?.execution_id || !["queued", "running"].includes(data.status)) return undefined;
    let cancelled = false;
    let timer;
    const poll = async () => {
      try {
        const latest = await api.getExecution(data.execution_id);
        if (cancelled) return;
        setData(latest);
        if (["completed", "failed", "cancelled"].includes(latest.status)) return;
      } catch (err) {
        if (!cancelled) setError(err.message);
      }
      if (!cancelled) timer = window.setTimeout(poll, 1500);
    };
    timer = window.setTimeout(poll, 800);
    return () => { cancelled = true; window.clearTimeout(timer); };
  }, [data?.execution_id, data?.status]);

  const fetchExecution = async () => {
    setLoading(true);
    setError("");
    try {
      setData(await api.getExecution(id));
    } catch (err) {
      setError(err.message);
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold">Execution monitor</h2>
        <p className="mt-1 text-sm text-slate-500">Inspect persisted workflow execution results.</p>
      </div>

      <div className="flex max-w-xl gap-2">
        <input value={id} onChange={e => setId(e.target.value)}
          type="number" min="1" placeholder="Execution ID"
          className="min-w-0 flex-1 rounded-lg border border-[#303444] bg-[#10131b] px-4 py-3 text-sm outline-none focus:border-violet-500" />
        <button onClick={fetchExecution} disabled={loading || !id}
          className="flex items-center gap-2 rounded-lg bg-violet-600 px-4 text-sm font-medium disabled:opacity-50">
          <Search size={16} /> Find
        </button>
      </div>

      {error && <p className="flex items-center gap-2 text-sm text-red-400"><AlertCircle size={16}/>{error}</p>}

      {data && (
        <div className="rounded-xl border border-[#292d3b] bg-[#10131b] p-5">
          <div className="flex flex-wrap justify-between gap-3">
            <div>
              <p className="text-xs text-slate-500">EXECUTION #{data.execution_id}</p>
              <h3 className="mt-2 text-lg font-semibold">Workflow #{data.workflow_id}</h3>
            </div>
            <span className="h-fit rounded-full bg-emerald-500/10 px-3 py-1 text-xs text-emerald-400">{data.status}</span>
          </div>

          <div className="mt-5 space-y-3">
            {(data.steps?.length ? data.steps : data.results || []).map(step => (
              <div key={step.step} className="flex items-center justify-between gap-3 rounded-lg border border-[#252936] p-4">
                <div>
                  <p className="text-sm font-medium">{step.tool}</p>
                  <p className="mt-1 text-xs text-slate-500">Step {step.step}</p>
                </div>
                <span className={`text-xs ${step.status === "completed" ? "text-emerald-400" : ["queued", "pending", "running"].includes(step.status) ? "text-amber-300" : "text-red-300"}`}>{step.status}</span>
              </div>
            ))}
          </div>

          {data.error && <p className="mt-4 text-sm text-red-400">{data.error}</p>}

          <div className="mt-5 grid gap-3 border-t border-[#252936] pt-4 text-xs text-slate-500 sm:grid-cols-2">
            <p>Started: {data.started_at ? new Date(data.started_at).toLocaleString() : "—"}</p>
            <p>Completed: {data.completed_at ? new Date(data.completed_at).toLocaleString() : "—"}</p>
          </div>
        </div>
      )}

      {!data && !error && (
        <div className="rounded-xl border border-dashed border-[#303444] p-12 text-center">
          <Activity className="mx-auto text-slate-600" size={28}/>
          <p className="mt-3 text-sm text-slate-400">Search by execution ID to inspect results.</p>
        </div>
      )}
    </div>
  );
}
