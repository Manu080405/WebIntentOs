
import { useEffect, useState } from "react";
import {
  Sparkles,
  Send,
  CheckCircle2,
  Circle,
  ShieldCheck,
  Play,
  Loader2,
  AlertCircle,
  Workflow,
  ArrowRight,
  Clock3,
  Terminal,
  ChevronRight,
  Zap,
  LockKeyhole,
  Activity,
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
    return () => {
      cancelled = true;
      window.clearTimeout(pollTimer);
    };
  }, [execution?.execution_id, execution?.status]);

  const busy = Boolean(loading);

  return (
    <div className="mx-auto w-full max-w-[1150px] space-y-8 pb-10">

      {/* Header */}
      <div>
        <div className="mb-3 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[1.7px] text-[#78917d]">
          <Sparkles size={14} />
          Intent engine
        </div>

        <h2 className="text-[27px] font-semibold tracking-[-1px] text-[#263329] sm:text-[30px]">
          What needs to get done?
        </h2>

        <p className="mt-2 max-w-[620px] text-[13px] leading-[1.8] text-[#858e84]">
          Describe your business objective. WebIntentOS will translate it
          into a structured workflow ready for validation and execution.
        </p>
      </div>

      {/* Main workspace */}
      <section className="overflow-hidden rounded-xl border border-[#e0e7de] bg-white">

        {/* Input heading */}
        <div className="flex items-center justify-between border-b border-[#e9ede7] px-5 py-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#edf3ed] text-[#64836a]">
              <Terminal size={16} />
            </div>
            <div>
              <h3 className="text-[12px] font-semibold text-[#3b483d]">
                Business objective
              </h3>
              <p className="mt-0.5 text-[10px] text-[#929b91]">
                Describe the outcome you want to achieve
              </p>
            </div>
          </div>

          <span className="hidden items-center gap-1.5 text-[10px] font-medium text-[#8b968a] sm:flex">
            <LockKeyhole size={12} />
            Secure workspace
          </span>
        </div>

        {/* Text area */}
        <div className="p-4 sm:p-6">
          <textarea
            value={objective}
            onChange={e => setObjective(e.target.value)}
            placeholder="e.g. Investigate today's failed payments, compare with yesterday and prepare a report..."
            rows={5}
            maxLength={2000}
            className="min-h-[150px] w-full resize-y rounded-lg border border-transparent bg-[#fafbf9] p-4 text-[13px] leading-[1.9] text-[#344137] outline-none transition-colors placeholder:text-[#a5ada2] hover:border-[#e1e8df] focus:border-[#9db59b] focus:bg-white"
          />

          <div className="mt-3 flex flex-col gap-3 border-t border-[#edf0eb] pt-4 sm:flex-row sm:items-center sm:justify-between">
            <span className="text-[10px] tabular-nums text-[#a0a89e]">
              {objective.length} / 2000 characters
            </span>

            <button
              onClick={submitIntent}
              disabled={busy || objective.trim().length < 5}
              className="inline-flex h-11 items-center justify-center gap-2 rounded-lg bg-[#294535] px-5 text-[12px] font-semibold text-white transition-colors hover:bg-[#385a43] disabled:cursor-not-allowed disabled:opacity-40"
            >
              {loading === "planning" ? (
                <Loader2 className="animate-spin" size={15} />
              ) : (
                <Send size={15} />
              )}
              {loading === "planning" ? "Generating plan..." : "Generate workflow"}
              {loading !== "planning" && <ArrowRight size={14} />}
            </button>
          </div>
        </div>
      </section>

      {/* Examples */}
      {!workflow && !execution && (
        <section>
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-[10px] font-semibold uppercase tracking-[1.4px] text-[#929a90]">
              Suggested objectives
            </h3>
            <span className="text-[10px] text-[#a5ada2]">
              Select to use
            </span>
          </div>

          <div className="space-y-2">
            {examples.map((item, index) => (
              <button
                key={item}
                onClick={() => setObjective(item)}
                className="group flex w-full items-center justify-between gap-3 rounded-lg border border-[#e4e9e2] bg-white px-4 py-3.5 text-left transition-colors hover:border-[#c7d7c5] hover:bg-[#fafcf9]"
              >
                <div className="flex min-w-0 items-center gap-3">
                  <span className="text-[10px] font-semibold tabular-nums text-[#a2ada0]">
                    0{index + 1}
                  </span>
                  <span className="text-[11px] leading-[1.7] text-[#6f7c70] transition-colors group-hover:text-[#3d5942]">
                    {item}
                  </span>
                </div>
                <ChevronRight
                  size={15}
                  className="shrink-0 text-[#a4ada2] transition-transform group-hover:translate-x-1 group-hover:text-[#64836a]"
                />
              </button>
            ))}
          </div>
        </section>
      )}

      {/* Error */}
      {error && (
        <div className="flex items-start gap-3 rounded-lg border border-[#efd9d4] bg-[#fff8f6] p-4">
          <AlertCircle size={17} className="mt-0.5 shrink-0 text-[#b45e4d]" />
          <div>
            <p className="text-[12px] font-semibold text-[#984b3d]">
              Something went wrong
            </p>
            <p className="mt-1 text-[12px] leading-relaxed text-[#a46e63]">
              {error}
            </p>
          </div>
        </div>
      )}

      {/* Generated workflow */}
      {workflow && (
        <section className="overflow-hidden rounded-xl border border-[#e0e7de] bg-white">

          {/* Workflow header */}
          <div className="flex flex-col gap-3 border-b border-[#e8ece6] px-5 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#edf3ed] text-[#64836a]">
                <Workflow size={20} />
              </div>
              <div>
                <h3 className="text-[14px] font-semibold text-[#344137]">
                  Generated workflow
                </h3>
                <p className="mt-1 text-[10px] text-[#929b91]">
                  Workflow #{workflow.workflow_id}
                </p>
              </div>
            </div>

            <span className="inline-flex items-center gap-2 self-start rounded-md border border-[#e0e8dc] bg-[#f2f6ef] px-3 py-1.5 text-[10px] font-semibold capitalize text-[#628064] sm:self-center">
              <span className="h-1.5 w-1.5 rounded-full bg-[#719774]" />
              {workflow.status.replaceAll("_", " ")}
            </span>
          </div>

          {/* Objective */}
          <div className="border-b border-[#e9ede7] bg-[#fafbf9] px-5 py-4 sm:px-6">
            <p className="mb-2 text-[9px] font-semibold uppercase tracking-[1.3px] text-[#969f94]">
              Original objective
            </p>
            <p className="text-[12px] leading-[1.9] text-[#566357]">
              {objective}
            </p>
          </div>

          {/* Steps */}
          <div className="p-5 sm:p-6">
            <div className="mb-5 flex items-center justify-between">
              <div>
                <h4 className="text-[13px] font-semibold text-[#38453a]">
                  Planned operations
                </h4>
                <p className="mt-1 text-[10px] text-[#939b91]">
                  Ordered steps in the generated workflow
                </p>
              </div>
              <span className="text-[10px] font-medium text-[#929b91]">
                {workflow.plan.steps.length} STEPS
              </span>
            </div>

            <div className="space-y-0">
              {workflow.plan.steps.map((step, index) => (
                <div key={step.step} className="flex gap-3">
                  <div className="flex flex-col items-center">
                    <div className="z-10 grid h-8 w-8 shrink-0 place-items-center rounded-lg border border-[#e1e9df] bg-[#f2f6f0] text-[11px] font-semibold text-[#64836a]">
                      {index + 1}
                    </div>
                    {index !== workflow.plan.steps.length - 1 && (
                      <div className="my-1 h-8 w-px bg-[#e1e8df]" />
                    )}
                  </div>

                  <div className="mb-3 min-w-0 flex-1 rounded-lg border border-[#e6ebe4] bg-white p-4 transition-colors hover:border-[#cddbc9]">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="text-[12px] font-semibold leading-[1.7] text-[#354237]">
                          {step.description}
                        </p>
                        <div className="mt-2 flex items-center gap-1.5">
                          <Terminal size={11} className="text-[#879486]" />
                          <p className="text-[10px] text-[#8c978a]">
                            {step.tool}
                          </p>
                        </div>
                      </div>
                      <Circle size={14} className="mt-1 shrink-0 text-[#b1b9af]" />
                    </div>

                    {step.requires_approval && (
                      <div className="mt-3 flex items-center gap-2 border-t border-[#f0f1ed] pt-3 text-[10px] font-medium text-[#9a7c42]">
                        <ShieldCheck size={13} />
                        External side effect · Approval required
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Validation */}
          <div className="mx-5 mb-5 flex items-start gap-3 rounded-lg border border-[#dce9dc] bg-[#f3f8f1] p-4 sm:mx-6 sm:mb-6">
            <ShieldCheck size={19} className="mt-0.5 shrink-0 text-[#668b6c]" />
            <div>
              <p className="text-[12px] font-semibold text-[#527458]">
                Plan validation passed
              </p>
              <p className="mt-1 text-[11px] leading-[1.8] text-[#7d907c]">
                The generated operations passed the backend tool allowlist check.
              </p>
            </div>
          </div>

          {/* Actions */}
          <div className="border-t border-[#e8ece6] bg-[#fafbf9] p-5 sm:px-6">
            {workflow.status === "pending_approval" && (
              <div>
                <div className="mb-4 flex items-center gap-2 text-[11px] text-[#8d968b]">
                  <LockKeyhole size={13} />
                  This workflow requires approval before execution.
                </div>
                <button
                  onClick={approveWorkflow}
                  disabled={busy}
                  className="flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-[#294535] text-[12px] font-semibold text-white transition-colors hover:bg-[#385a43] disabled:opacity-50"
                >
                  {loading === "approving" ? (
                    <Loader2 className="animate-spin" size={16} />
                  ) : (
                    <ShieldCheck size={16} />
                  )}
                  Approve workflow
                </button>
              </div>
            )}

            {workflow.status === "approved" && (
              <div>
                <div className="mb-4 flex items-center gap-2 text-[11px] text-[#64816a]">
                  <CheckCircle2 size={14} />
                  Workflow approved and ready for execution.
                </div>
                <button
                  onClick={executeWorkflow}
                  disabled={busy}
                  className="flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-[#426d4c] text-[12px] font-semibold text-white transition-colors hover:bg-[#355c40] disabled:opacity-50"
                >
                  {loading === "executing" ? (
                    <Loader2 className="animate-spin" size={16} />
                  ) : (
                    <Play size={16} />
                  )}
                  Execute approved workflow
                </button>
              </div>
            )}

            {workflow.status === "completed" && !execution && (
              <div className="flex items-center gap-2 text-[12px] font-medium text-[#5b805f]">
                <CheckCircle2 size={16} />
                Workflow completed successfully.
              </div>
            )}
          </div>
        </section>
      )}

      {/* Execution results */}
      {execution && (
        <section className="overflow-hidden rounded-xl border border-[#e0e7de] bg-white">

          <div className="flex flex-col gap-3 border-b border-[#e8ece6] px-5 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#edf3ed] text-[#64836a]">
                <Activity size={19} />
              </div>
              <div>
                <h3 className="text-[14px] font-semibold text-[#344137]">
                  Execution results
                </h3>
                <p className="mt-1 text-[10px] text-[#929b91]">
                  Execution ID: {execution.execution_id}
                </p>
              </div>
            </div>

            <span className={`inline-flex items-center gap-2 self-start rounded-md border px-3 py-1.5 text-[10px] font-semibold capitalize sm:self-center ${
              execution.status === "completed"
                ? "border-[#dce9dc] bg-[#edf5ed] text-[#527a59]"
                : ["queued", "running"].includes(execution.status)
                  ? "border-[#eee5d2] bg-[#faf5e9] text-[#92783e]"
                  : "border-[#efd9d4] bg-[#fff3f0] text-[#ad5949]"
            }`}>
              {["queued", "running"].includes(execution.status) && (
                <Loader2 size={12} className="animate-spin" />
              )}
              {execution.status}
            </span>
          </div>

          <div className="space-y-3 p-5 sm:p-6">
            {(execution.steps?.length ? execution.steps : execution.results || []).map(result => (
              <div key={result.step} className="overflow-hidden rounded-lg border border-[#e4e9e2]">
                <div className="flex flex-wrap items-center gap-2 bg-[#fafbf9] px-4 py-3">
                  {result.status === "completed" ? (
                    <CheckCircle2 size={16} className="text-[#668a6b]" />
                  ) : ["queued", "pending", "running"].includes(result.status) ? (
                    <Loader2 size={16} className="animate-spin text-[#a58a4d]" />
                  ) : (
                    <AlertCircle size={16} className="text-[#b45e4d]" />
                  )}

                  <span className="text-[12px] font-semibold text-[#405044]">
                    {result.tool}
                  </span>

                  <span className="ml-auto text-[10px] font-medium capitalize text-[#8b958a]">
                    {result.status}
                  </span>
                </div>

                {(result.result || result.output || result.error) && (
                  <pre className="overflow-x-auto whitespace-pre-wrap break-words border-t border-[#e9ede7] bg-white p-4 text-[11px] leading-[1.8] text-[#657165]">
                    {JSON.stringify(result.result ?? result.output ?? result.error, null, 2)}
                  </pre>
                )}
              </div>
            ))}
          </div>

          {["queued", "running"].includes(execution.status) && (
            <div className="flex items-center gap-2 border-t border-[#e8ece6] bg-[#fafbf9] px-5 py-4 text-[11px] text-[#8b957f] sm:px-6">
              <Loader2 size={14} className="animate-spin" />
              Execution is in progress. Results update automatically.
            </div>
          )}
        </section>
      )}
    </div>
  );
}
