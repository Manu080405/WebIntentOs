
import { useState } from "react";
import {
  History,
  Search,
  ShieldCheck,
  AlertCircle,
  Clock3,
  FileSearch,
  Activity,
} from "lucide-react";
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
    <div className="mx-auto w-full max-w-[1200px] space-y-8 pb-10">
      {/* Page heading */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="mb-3 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[1.7px] text-[#78917d]">
            <History size={13} />
            System records
          </div>
          <h2 className="text-[27px] font-semibold tracking-[-1px] text-[#202922]">
            Audit history
          </h2>
          <p className="mt-2 text-[13px] leading-relaxed text-[#858d84]">
            Inspect the recorded activity and event details of an execution.
          </p>
        </div>

        <div className="flex items-center gap-2 self-start rounded-md border border-[#e1e8e0] bg-[#f4f7f2] px-3 py-2 text-[11px] font-medium text-[#607665]">
          <ShieldCheck size={14} />
          Immutable event records
        </div>
      </div>

      {/* Search section */}
      <section className="border-y border-[#e6e9e4] py-6">
        <div className="mb-4">
          <h3 className="text-[13px] font-semibold text-[#303a31]">
            Find execution records
          </h3>
          <p className="mt-1 text-[12px] text-[#929991]">
            Enter an execution ID to retrieve its audit trail.
          </p>
        </div>

        <div className="flex max-w-[560px] flex-col gap-3 sm:flex-row">
          <div className="relative min-w-0 flex-1">
            <FileSearch
              size={17}
              className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[#929b91]"
            />
            <input
              type="number"
              min="1"
              value={id}
              onChange={(e) => setId(e.target.value)}
              placeholder="Execution ID"
              className="h-11 w-full rounded-lg border border-[#dfe4dc] bg-white pl-10 pr-4 text-[13px] text-[#303a31] outline-none transition-colors placeholder:text-[#a4aaa2] hover:border-[#bfcbbf] focus:border-[#64866b] focus:ring-2 focus:ring-[#64866b]/10"
            />
          </div>

          <button
            onClick={fetchAudit}
            disabled={loading || !id}
            className="flex h-11 items-center justify-center gap-2 rounded-lg bg-[#294535] px-6 text-[12px] font-semibold text-white transition-colors hover:bg-[#365b43] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#64866b] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? (
              <Activity size={16} className="animate-pulse" />
            ) : (
              <Search size={16} />
            )}
            {loading ? "Inspecting..." : "Inspect records"}
          </button>
        </div>
      </section>

      {/* Error */}
      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-[#efd9d4] bg-[#fff8f6] p-4">
          <AlertCircle size={18} className="mt-0.5 shrink-0 text-[#b45e4d]" />
          <div>
            <p className="text-[12px] font-semibold text-[#984b3d]">
              Unable to retrieve audit records
            </p>
            <p className="mt-1 text-[12px] text-[#a46e63]">{error}</p>
          </div>
        </div>
      )}

      {/* Audit results */}
      {data && (
        <section className="overflow-hidden rounded-xl border border-[#e3e8e1] bg-white">
          <div className="flex flex-col gap-4 border-b border-[#e9ece7] px-5 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
            <div>
              <div className="flex items-center gap-2">
                <span className="text-[10px] font-semibold uppercase tracking-[1.4px] text-[#899188]">
                  Execution record
                </span>
                <span className="h-1 w-1 rounded-full bg-[#a6afa4]" />
                <span className="text-[10px] text-[#8c968b]">
                  Audit trail
                </span>
              </div>

              <h3 className="mt-2 text-[20px] font-semibold tracking-[-0.5px] text-[#263329]">
                Execution #{data.execution_id}
              </h3>
              <p className="mt-1 text-[12px] text-[#929991]">
                {data.total_events} recorded events
              </p>
            </div>

            <div className="flex items-center gap-2 self-start rounded-md bg-[#edf5ed] px-3 py-2 text-[11px] font-medium text-[#52785a] sm:self-center">
              <ShieldCheck size={15} />
              Record retrieved
            </div>
          </div>

          {/* Event timeline */}
          <div className="px-5 py-6 sm:px-7">
            <div className="mb-7 flex items-center justify-between">
              <h4 className="text-[12px] font-semibold text-[#39453b]">
                Event timeline
              </h4>
              <span className="text-[10px] font-medium text-[#a0a69e]">
                {data.total_events} EVENTS
              </span>
            </div>

            {data.events.length > 0 ? (
              <div className="space-y-0">
                {data.events.map((event, index) => (
                  <div key={index} className="flex gap-4">
                    <div className="flex w-9 shrink-0 flex-col items-center">
                      <div className="z-10 grid h-9 w-9 place-items-center rounded-full border border-[#dfe8df] bg-[#f2f6f1] text-[#55775d]">
                        <History size={16} strokeWidth={1.8} />
                      </div>
                      {index !== data.events.length - 1 && (
                        <div className="my-1 min-h-8 w-px flex-1 bg-[#e5eae3]" />
                      )}
                    </div>

                    <div className="min-w-0 flex-1 pb-7">
                      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                        <div>
                          <h5 className="text-[13px] font-semibold capitalize text-[#303b32]">
                            {event.action.replaceAll("_", " ")}
                          </h5>
                          <div className="mt-1 flex items-center gap-1.5 text-[11px] text-[#969e95]">
                            <Clock3 size={12} />
                            {event.created_at
                              ? new Date(event.created_at).toLocaleString()
                              : "Timestamp unavailable"}
                          </div>
                        </div>

                        <span className="self-start rounded border border-[#e7ebe5] bg-[#f8faf7] px-2 py-1 text-[9px] font-medium uppercase tracking-wider text-[#8a9489]">
                          Event {index + 1}
                        </span>
                      </div>

                      <div className="mt-3 overflow-hidden rounded-lg border border-[#e8ebe6] bg-[#f8f9f7]">
                        <div className="flex items-center justify-between border-b border-[#e8ebe6] px-3.5 py-2.5">
                          <span className="text-[10px] font-semibold uppercase tracking-[1.2px] text-[#858e84]">
                            Event details
                          </span>
                          <span className="text-[9px] text-[#a0a79f]">
                            JSON
                          </span>
                        </div>
                        <pre className="overflow-x-auto whitespace-pre-wrap break-words px-4 py-3 text-[11px] leading-[1.8] text-[#59665a]">
                          {JSON.stringify(event.details, null, 2)}
                        </pre>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="py-10 text-center">
                <History
                  size={25}
                  className="mx-auto text-[#a5afa3]"
                />
                <p className="mt-3 text-[13px] font-medium text-[#48564a]">
                  No events recorded
                </p>
                <p className="mt-1 text-[11px] text-[#969e95]">
                  This execution does not have any audit events.
                </p>
              </div>
            )}
          </div>
        </section>
      )}

      {/* Initial state */}
      {!data && !error && (
        <div className="flex min-h-[280px] flex-col items-center justify-center border border-dashed border-[#dce3da] bg-[#fafbf9] px-6 text-center">
          <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl border border-[#e3e9e1] bg-white text-[#78917d]">
            <History size={24} strokeWidth={1.5} />
          </div>

          <h3 className="text-[14px] font-semibold text-[#374339]">
            No execution selected
          </h3>
          <p className="mt-2 max-w-[340px] text-[12px] leading-[1.8] text-[#929991]">
            Enter an execution ID above to explore its recorded events,
            timestamps and detailed audit information.
          </p>
        </div>
      )}
    </div>
  );
}
