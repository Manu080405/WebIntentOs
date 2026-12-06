
import { useEffect, useMemo, useState } from "react";
import {
  Search,
  Activity,
  AlertCircle,
  ChevronDown,
  ChevronUp,
  CheckCircle2,
  XCircle,
  Clock3,
  Copy,
  Check,
  Braces,
  RefreshCw,
  ShieldCheck,
  Workflow,
  FileJson,
  Terminal,
} from "lucide-react";
import { api } from "../services/api";

const TERMINAL_STATUSES = ["completed", "failed", "cancelled"];

function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? String(value)
    : date.toLocaleString();
}

function formatJson(value) {
  if (value === undefined || value === null) return null;

  if (typeof value === "string") {
    try {
      return JSON.stringify(JSON.parse(value), null, 2);
    } catch {
      return value;
    }
  }

  return JSON.stringify(value, null, 2);
}

function getStepOutput(step) {
  return (
    step.output ??
    step.result ??
    step.output_data ??
    step.response ??
    step.result_data ??
    null
  );
}

function getStepInput(step) {
  return (
    step.parameters ??
    step.inputs ??
    step.input ??
    step.arguments ??
    null
  );
}

function getStepError(step) {
  if (typeof step.error === "string") return step.error;
  if (step.error) return formatJson(step.error);

  if (step.status === "failed") {
    return step.message || step.detail || "Step execution failed.";
  }

  return null;
}

function StatusBadge({ status }) {
  const styles = {
    completed: "border-[#d9e9db] bg-[#edf5ed] text-[#4d7856]",
    failed: "border-[#efd9d4] bg-[#fff3f0] text-[#ad5949]",
    running: "border-[#eee4c9] bg-[#faf5e8] text-[#9a7839]",
    queued: "border-[#dce6ed] bg-[#eff5f8] text-[#587d91]",
    pending: "border-[#e6e9e3] bg-[#f3f5f1] text-[#858e83]",
    cancelled: "border-[#e6e9e3] bg-[#f3f5f1] text-[#858e83]",
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-[10px] font-semibold capitalize tracking-wide ${
        styles[status] || styles.pending
      }`}
    >
      {status === "completed" && <CheckCircle2 size={12} />}
      {status === "failed" && <XCircle size={12} />}
      {status === "running" && (
        <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#b18b40]" />
      )}
      {status || "unknown"}
    </span>
  );
}

function JsonPanel({ title, value, emptyText = "No data available." }) {
  const [copied, setCopied] = useState(false);
  const formatted = formatJson(value);

  const copyContent = async () => {
    if (!formatted) return;

    try {
      await navigator.clipboard.writeText(formatted);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      setCopied(false);
    }
  };

  return (
    <div className="overflow-hidden rounded-lg border border-[#e2e7df] bg-[#f8faf7]">
      <div className="flex items-center justify-between border-b border-[#e5eae3] px-4 py-3">
        <div className="flex items-center gap-2">
          <Braces size={15} className="text-[#66846b]" />
          <span className="text-[12px] font-semibold text-[#455347]">
            {title}
          </span>
        </div>

        {formatted && (
          <button
            onClick={copyContent}
            className="flex items-center gap-1.5 rounded-md px-2 py-1 text-[10px] font-medium text-[#858f84] transition-colors hover:bg-[#e9eee7] hover:text-[#405a45]"
          >
            {copied ? <Check size={13} /> : <Copy size={13} />}
            {copied ? "Copied" : "Copy"}
          </button>
        )}
      </div>

      {formatted ? (
        <pre className="max-h-[450px] overflow-auto whitespace-pre-wrap break-words p-4 font-mono text-[11px] leading-[1.9] text-[#526254]">
          {formatted}
        </pre>
      ) : (
        <p className="p-4 text-[11px] text-[#929b90]">{emptyText}</p>
      )}
    </div>
  );
}

function StepCard({ step, expanded, onToggle }) {
  const output = getStepOutput(step);
  const input = getStepInput(step);
  const error = getStepError(step);

  const dependencies =
    step.depends_on ??
    step.dependencies ??
    [];

  return (
    <div className="overflow-hidden rounded-xl border border-[#e3e8e1] bg-white transition-colors hover:border-[#cdd9cc]">
      <button
        onClick={onToggle}
        className="flex w-full items-center justify-between gap-4 px-4 py-4 text-left transition-colors hover:bg-[#fafbf9] sm:px-5"
      >
        <div className="flex min-w-0 items-center gap-3">
          <div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border text-[12px] font-semibold ${
            step.status === "completed"
              ? "border-[#dce9dc] bg-[#edf5ed] text-[#577d5c]"
              : step.status === "failed"
                ? "border-[#f0ded9] bg-[#fff3f0] text-[#b25e4d]"
                : step.status === "running"
                  ? "border-[#eee5ce] bg-[#faf5e8] text-[#9a7839]"
                  : "border-[#e4e9e2] bg-[#f3f6f1] text-[#718372]"
          }`}>
            {step.step ?? "—"}
          </div>

          <div className="min-w-0">
            <p className="truncate text-[13px] font-semibold text-[#344137]">
              {step.tool || step.name || "Unnamed operation"}
            </p>

            <p className="mt-1 text-[10px] text-[#929b91]">
              Step {step.step ?? "—"}
              {dependencies.length > 0 &&
                ` · Depends on ${dependencies.join(", ")}`}
            </p>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-3">
          <StatusBadge status={step.status} />

          {expanded ? (
            <ChevronUp size={17} className="text-[#89948a]" />
          ) : (
            <ChevronDown size={17} className="text-[#89948a]" />
          )}
        </div>
      </button>

      {expanded && (
        <div className="space-y-5 border-t border-[#e9ece7] bg-[#fcfdfb] p-4 sm:p-5">
          {step.description && (
            <div>
              <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-[1.2px] text-[#89948a]">
                Description
              </p>
              <p className="text-[12px] leading-6 text-[#586458]">
                {step.description}
              </p>
            </div>
          )}

          <div className="grid gap-3 sm:grid-cols-2">
            <div className="rounded-lg border border-[#e5eae3] bg-white p-3.5">
              <div className="flex items-center gap-2 text-[10px] font-medium text-[#929b90]">
                <Clock3 size={13} />
                Started
              </div>
              <p className="mt-2 text-[11px] font-medium text-[#465448]">
                {formatDate(step.started_at)}
              </p>
            </div>

            <div className="rounded-lg border border-[#e5eae3] bg-white p-3.5">
              <div className="flex items-center gap-2 text-[10px] font-medium text-[#929b90]">
                <CheckCircle2 size={13} />
                Completed
              </div>
              <p className="mt-2 text-[11px] font-medium text-[#465448]">
                {formatDate(step.completed_at || step.finished_at)}
              </p>
            </div>
          </div>

          {input !== null && input !== undefined && (
            <JsonPanel title="Input parameters" value={input} />
          )}

          {output !== null && output !== undefined && (
            <JsonPanel title="Execution output" value={output} />
          )}

          {error && (
            <div className="rounded-lg border border-[#efd9d4] bg-[#fff8f6] p-4">
              <div className="mb-2 flex items-center gap-2 text-[12px] font-semibold text-[#a65343]">
                <AlertCircle size={15} />
                Execution error
              </div>

              <pre className="whitespace-pre-wrap break-words text-[11px] leading-[1.8] text-[#a56c61]">
                {error}
              </pre>
            </div>
          )}

          {step.requires_approval !== undefined && (
            <div className="flex items-center justify-between rounded-lg border border-[#e5eae3] bg-white px-3.5 py-3">
              <span className="text-[11px] font-medium text-[#778176]">
                Approval required
              </span>
              <span className={`text-[11px] font-semibold ${
                step.requires_approval ? "text-[#a17d39]" : "text-[#62816a]"
              }`}>
                {step.requires_approval ? "Yes" : "No"}
              </span>
            </div>
          )}

          {!input && !output && !error && (
            <p className="rounded-lg bg-[#f3f6f1] p-3 text-[11px] text-[#8a9588]">
              The API did not return input or output details for this step.
            </p>
          )}
        </div>
      )}
    </div>
  );
}

export default function Executions() {
  const [id, setId] = useState("18");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [expandedAll, setExpandedAll] = useState(false);
  const [expandedSteps, setExpandedSteps] = useState({});

  useEffect(() => {
    if (
      !data?.execution_id ||
      !["queued", "running"].includes(data.status)
    ) {
      return undefined;
    }

    let cancelled = false;
    let timer;

    const poll = async () => {
      try {
        const latest = await api.getExecution(data.execution_id);

        if (cancelled) return;

        setData(latest);

        if (TERMINAL_STATUSES.includes(latest.status)) return;
      } catch (err) {
        if (!cancelled) setError(err.message);
      }

      if (!cancelled) {
        timer = window.setTimeout(poll, 1500);
      }
    };

    timer = window.setTimeout(poll, 800);

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [data?.execution_id, data?.status]);

  const steps = useMemo(
    () => data?.steps?.length ? data.steps : data?.results || [],
    [data]
  );

  const counts = useMemo(() => {
    return {
      total: steps.length,
      completed: steps.filter(s => s.status === "completed").length,
      failed: steps.filter(s => s.status === "failed").length,
      running: steps.filter(s => s.status === "running").length,
      pending: steps.filter(s =>
        ["pending", "queued"].includes(s.status)
      ).length,
    };
  }, [steps]);

  const fetchExecution = async () => {
    if (!id || Number(id) < 1) return;

    setLoading(true);
    setError("");
    setData(null);
    setExpandedSteps({});
    setExpandedAll(false);

    try {
      setData(await api.getExecution(id));
    } catch (err) {
      setError(err.message || "Unable to fetch execution.");
    } finally {
      setLoading(false);
    }
  };

  const toggleAll = () => {
    const nextValue = !expandedAll;
    setExpandedAll(nextValue);
    setExpandedSteps(
      Object.fromEntries(
        steps.map((step, index) => [
          step.id ?? `${step.step ?? index}-${step.tool}`,
          nextValue,
        ])
      )
    );
  };

  const toggleStep = (key) => {
    setExpandedSteps((current) => ({
      ...current,
      [key]: !(current[key] ?? expandedAll),
    }));
  };

  return (
    <div className="mx-auto w-full max-w-[1250px] space-y-8 pb-10">
      {/* Page heading */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="mb-3 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[1.7px] text-[#78917d]">
            <Activity size={13} />
            Workflow observability
          </div>

          <h2 className="text-[27px] font-semibold tracking-[-1px] text-[#263329]">
            Execution monitor
          </h2>

          <p className="mt-2 text-[13px] leading-relaxed text-[#858e84]">
            Inspect workflow activity, operation details and execution results.
          </p>
        </div>

        <div className="flex items-center gap-2 self-start rounded-md border border-[#e1e8e0] bg-[#f4f7f2] px-3 py-2 text-[10px] font-medium text-[#607665]">
          <ShieldCheck size={14} />
          Execution observability
        </div>
      </div>

      {/* Search */}
      <section className="border-y border-[#e6e9e4] py-6">
        <form
          onSubmit={e => {
            e.preventDefault();
            fetchExecution();
          }}
          className="flex max-w-[590px] flex-col gap-3 sm:flex-row"
        >
          <div className="relative min-w-0 flex-1">
            <Search
              size={16}
              className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[#939c91]"
            />
            <input
              value={id}
              onChange={e => setId(e.target.value)}
              type="number"
              min="1"
              placeholder="Execution ID"
              className="h-11 w-full rounded-lg border border-[#dfe5dc] bg-white pl-10 pr-4 text-[13px] text-[#344137] outline-none transition-colors placeholder:text-[#a4aca2] hover:border-[#c5d0c2] focus:border-[#66856c] focus:ring-2 focus:ring-[#66856c]/10"
            />
          </div>

          <button
            type="submit"
            disabled={loading || !id}
            className="flex h-11 items-center justify-center gap-2 rounded-lg bg-[#294535] px-6 text-[12px] font-semibold text-white transition-colors hover:bg-[#365b43] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? (
              <RefreshCw size={15} className="animate-spin" />
            ) : (
              <Search size={15} />
            )}
            {loading ? "Retrieving..." : "Find execution"}
          </button>
        </form>
      </section>

      {/* Error */}
      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-[#efd9d4] bg-[#fff8f6] p-4">
          <AlertCircle size={17} className="mt-0.5 shrink-0 text-[#b45e4d]" />
          <div>
            <p className="text-[12px] font-semibold text-[#984b3d]">
              Unable to retrieve execution
            </p>
            <p className="mt-1 text-[12px] text-[#a46e63]">{error}</p>
          </div>
        </div>
      )}

      {data && (
        <div className="space-y-7">
          {/* Execution overview */}
          <section className="overflow-hidden rounded-xl border border-[#e2e8e0] bg-white">
            <div className="flex flex-col gap-4 border-b border-[#e8ece6] px-5 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
              <div>
                <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[1.4px] text-[#8c968b]">
                  <Workflow size={13} />
                  Execution record
                </div>

                <h3 className="mt-2 text-[20px] font-semibold tracking-[-0.5px] text-[#29362c]">
                  Execution #{data.execution_id}
                </h3>

                <p className="mt-1 text-[11px] text-[#939b91]">
                  Workflow #{data.workflow_id}
                </p>
              </div>

              <div className="flex items-center gap-3">
                {["queued", "running"].includes(data.status) && (
                  <span className="flex items-center gap-1.5 text-[10px] font-medium text-[#9a7839]">
                    <RefreshCw size={12} className="animate-spin" />
                    Updating
                  </span>
                )}
                <StatusBadge status={data.status} />
              </div>
            </div>

            {/* Metrics */}
            <div className="grid grid-cols-2 divide-x divide-y divide-[#e9ede7] sm:grid-cols-4 sm:divide-y-0">
              {[
                {
                  label: "Total steps",
                  value: counts.total,
                  color: "text-[#354337]",
                },
                {
                  label: "Completed",
                  value: counts.completed,
                  color: "text-[#58805e]",
                },
                {
                  label: "Failed",
                  value: counts.failed,
                  color: "text-[#b45e4d]",
                },
                {
                  label: "Pending / Running",
                  value: counts.pending + counts.running,
                  color: "text-[#a17d3c]",
                },
              ].map(item => (
                <div key={item.label} className="px-5 py-5 sm:px-6">
                  <p className="text-[10px] font-medium text-[#919a90]">
                    {item.label}
                  </p>
                  <p className={`mt-2 text-[26px] font-semibold tracking-[-0.8px] ${item.color}`}>
                    {item.value}
                  </p>
                </div>
              ))}
            </div>

            {/* Progress */}
            {counts.total > 0 && (
              <div className="border-t border-[#e8ece6] px-5 py-5 sm:px-6">
                <div className="mb-3 flex items-center justify-between">
                  <span className="text-[11px] font-semibold text-[#526052]">
                    Execution progress
                  </span>
                  <span className="text-[12px] font-semibold tabular-nums text-[#45634a]">
                    {Math.round(
                      (counts.completed / counts.total) * 100
                    )}%
                  </span>
                </div>

                <div className="flex h-2 overflow-hidden rounded-full bg-[#edf0eb]">
                  <div
                    className="bg-[#6e9a73] transition-all duration-500"
                    style={{
                      width: `${(counts.completed / counts.total) * 100}%`,
                    }}
                  />
                  <div
                    className="bg-[#c87563] transition-all duration-500"
                    style={{
                      width: `${(counts.failed / counts.total) * 100}%`,
                    }}
                  />
                  <div
                    className="bg-[#c5a253] transition-all duration-500"
                    style={{
                      width: `${(counts.running / counts.total) * 100}%`,
                    }}
                  />
                </div>

                <div className="mt-3 flex flex-wrap gap-x-5 gap-y-2">
                  {[
                    ["Completed", "#6e9a73"],
                    ["Failed", "#c87563"],
                    ["Running", "#c5a253"],
                  ].map(([label, color]) => (
                    <span
                      key={label}
                      className="flex items-center gap-1.5 text-[10px] text-[#899389]"
                    >
                      <span
                        className="h-1.5 w-1.5 rounded-full"
                        style={{ backgroundColor: color }}
                      />
                      {label}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Metadata */}
            <div className="grid gap-4 border-t border-[#e8ece6] bg-[#fafbf9] px-5 py-4 sm:grid-cols-2 sm:px-6">
              <div>
                <p className="flex items-center gap-1.5 text-[10px] font-medium text-[#969f95]">
                  <Clock3 size={12} />
                  Started
                </p>
                <p className="mt-1.5 text-[11px] font-medium text-[#526052]">
                  {formatDate(data.started_at)}
                </p>
              </div>

              <div>
                <p className="flex items-center gap-1.5 text-[10px] font-medium text-[#969f95]">
                  <CheckCircle2 size={12} />
                  Completed
                </p>
                <p className="mt-1.5 text-[11px] font-medium text-[#526052]">
                  {formatDate(data.completed_at)}
                </p>
              </div>
            </div>

            {data.error && (
              <div className="border-t border-[#f0ded9] bg-[#fff8f6] px-5 py-4 text-[12px] text-[#a45d50]">
                <div className="mb-1 flex items-center gap-2 font-semibold">
                  <AlertCircle size={14} />
                  Execution error
                </div>
                {data.error}
              </div>
            )}
          </section>

          {/* Steps */}
          <section>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-[15px] font-semibold text-[#303c32]">
                    Execution steps
                  </h3>
                  <span className="rounded-md bg-[#eef3ed] px-2 py-0.5 text-[10px] font-semibold text-[#648068]">
                    {steps.length}
                  </span>
                </div>
                <p className="mt-1.5 text-[11px] text-[#929a90]">
                  Inspect individual operations, parameters and outputs.
                </p>
              </div>

              <button
                onClick={toggleAll}
                className="flex items-center gap-1.5 rounded-md border border-[#e2e8e0] bg-white px-3 py-2 text-[10px] font-semibold text-[#627563] transition-colors hover:bg-[#f3f6f1]"
              >
                {expandedAll ? (
                  <ChevronUp size={13} />
                ) : (
                  <ChevronDown size={13} />
                )}
                {expandedAll ? "Collapse all" : "Expand all"}
              </button>
            </div>

            <div className="space-y-2.5">
              {steps.map((step, index) => {
                const key = step.id ?? `${step.step ?? index}-${step.tool}`;
                return (
                  <StepCard
                    key={key}
                    step={step}
                    expanded={expandedSteps[key] ?? expandedAll}
                    onToggle={() => toggleStep(key)}
                  />
                );
              })}
            </div>
          </section>

          {/* Raw execution response */}
          <details className="overflow-hidden rounded-xl border border-[#e2e8e0] bg-white">
            <summary className="flex cursor-pointer list-none items-center justify-between px-5 py-4 transition-colors hover:bg-[#fafbf9] [&::-webkit-details-marker]:hidden">
              <div className="flex items-center gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#eef3ed] text-[#66846b]">
                  <FileJson size={16} />
                </div>
                <div>
                  <p className="text-[12px] font-semibold text-[#455347]">
                    Complete execution response
                  </p>
                  <p className="mt-0.5 text-[10px] text-[#969e94]">
                    Inspect the raw API payload
                  </p>
                </div>
              </div>
              <ChevronDown size={16} className="text-[#929b91]" />
            </summary>

            <div className="border-t border-[#e8ece6] p-4">
              <JsonPanel title="Raw API response" value={data} />
            </div>
          </details>
        </div>
      )}

      {/* Empty state */}
      {!data && !error && (
        <div className="flex min-h-[300px] flex-col items-center justify-center border border-dashed border-[#dce3da] bg-[#fafbf9] px-6 text-center">
          <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl border border-[#e3e9e1] bg-white text-[#78917d]">
            <Terminal size={24} strokeWidth={1.5} />
          </div>

          <h3 className="text-[14px] font-semibold text-[#374339]">
            No execution selected
          </h3>

          <p className="mt-2 max-w-[360px] text-[12px] leading-[1.8] text-[#929991]">
            Search using an execution ID to inspect workflow progress,
            individual operations, tool inputs and persisted results.
          </p>
        </div>
      )}
    </div>
  );
}
