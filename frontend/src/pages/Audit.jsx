
import { useState } from "react";
import { History, Search, ShieldCheck, AlertCircle } from "lucide-react";
import { api } from "../services/api";

export default function Audit() {
  const [id, setId] = useState("1");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const fetchAudit = async () => {
    setLoading(true);
    setError("");
    try {
      setData(await api.getAudit(id));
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
        <h2 className="text-xl font-semibold">Audit history</h2>
        <p className="mt-1 text-sm text-slate-500">Inspect recorded events for an execution.</p>
      </div>

      <div className="flex max-w-xl gap-2">
        <input type="number" min="1" value={id} onChange={e => setId(e.target.value)}
          placeholder="Execution ID"
          className="min-w-0 flex-1 rounded-lg border border-[#303444] bg-[#10131b] px-4 py-3 text-sm outline-none focus:border-violet-500"/>
        <button onClick={fetchAudit} disabled={loading || !id}
          className="flex items-center gap-2 rounded-lg bg-violet-600 px-4 text-sm font-medium disabled:opacity-50">
          <Search size={16}/> Inspect
        </button>
      </div>

      {error && <p className="flex items-center gap-2 text-sm text-red-400"><AlertCircle size={16}/>{error}</p>}

      {data && (
        <div className="rounded-xl border border-[#292d3b] bg-[#10131b] p-5">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold">Execution #{data.execution_id}</h3>
              <p className="mt-1 text-xs text-slate-500">{data.total_events} recorded events</p>
            </div>
            <ShieldCheck className="text-emerald-400" size={22}/>
          </div>

          <div className="mt-6 space-y-5">
            {data.events.map((event, index) => (
              <div key={index} className="flex gap-3">
                <div className="flex flex-col items-center">
                  <div className="grid h-8 w-8 place-items-center rounded-full bg-violet-500/10 text-violet-400">
                    <History size={15}/>
                  </div>
                  {index !== data.events.length - 1 && <div className="mt-2 h-full w-px bg-[#303444]"/>}
                </div>
                <div className="min-w-0 flex-1 pb-4">
                  <p className="text-sm font-medium">{event.action.replaceAll("_", " ")}</p>
                  <p className="mt-1 text-xs text-slate-500">{event.created_at ? new Date(event.created_at).toLocaleString() : "Timestamp unavailable"}</p>
                  <pre className="mt-2 overflow-x-auto whitespace-pre-wrap rounded-lg bg-[#090c12] p-3 text-xs text-slate-400">{JSON.stringify(event.details, null, 2)}</pre>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {!data && !error && (
        <div className="rounded-xl border border-dashed border-[#303444] p-12 text-center">
          <History className="mx-auto text-slate-600" size={28}/>
          <p className="mt-3 text-sm text-slate-400">Search for an execution to inspect its audit events.</p>
        </div>
      )}
    </div>
  );
}
