
import { Link } from "react-router-dom";
import {
  ArrowUpRight,
  Command,
  Workflow,
  ShieldCheck,
  Activity,
  Zap,
  ArrowRight,
  CircleDot,
  GitBranch,
  Terminal,
  LockKeyhole,
  ChevronRight,
} from "lucide-react";

const capabilities = [
  {
    icon: Command,
    number: "01",
    title: "Intent understanding",
    desc: "Translate business objectives into structured operations.",
    accent: "text-[#64856c] bg-[#edf3ed]",
  },
  {
    icon: ShieldCheck,
    number: "02",
    title: "Permission validation",
    desc: "Validate every operation before execution.",
    accent: "text-[#66839a] bg-[#edf2f6]",
  },
  {
    icon: Workflow,
    number: "03",
    title: "Workflow orchestration",
    desc: "Execute controlled, ordered business workflows.",
    accent: "text-[#8b79a0] bg-[#f2eef6]",
  },
  {
    icon: Activity,
    number: "04",
    title: "Execution verification",
    desc: "Track outcomes and maintain an auditable history.",
    accent: "text-[#9b8151] bg-[#f7f2e8]",
  },
];

export default function Overview() {
  return (
    <div className="mx-auto w-full max-w-[1250px] space-y-10 pb-10">

      {/* Hero */}
      <section className="relative overflow-hidden border border-[#dce4da] bg-[#edf2eb]">
        <div className="relative z-10 grid lg:grid-cols-[1.35fr_0.65fr]">
          <div className="px-7 py-10 sm:px-10 sm:py-14 lg:py-16">
            <div className="mb-7 flex items-center gap-2.5">
              <span className="flex h-7 w-7 items-center justify-center rounded-md bg-[#294535] text-white">
                <Zap size={14} />
              </span>
              <span className="text-[10px] font-semibold tracking-[1.8px] text-[#607b64]">
                INTENT-DRIVEN EXECUTION
              </span>
            </div>

            <h2 className="max-w-[600px] text-[34px] font-semibold leading-[1.13] tracking-[-1.5px] text-[#26352a] sm:text-[43px]">
              From business intent
              <br />
              to <span className="text-[#64836a]">actual execution.</span>
            </h2>

            <p className="mt-5 max-w-[490px] text-[13px] leading-[1.9] text-[#687669]">
              Describe what needs to happen. WebIntentOS builds a workflow,
              validates permissions and executes approved operations.
            </p>

            <Link
              to="/workspace"
              className="mt-8 inline-flex h-12 items-center gap-3 rounded-lg bg-[#294535] px-5 text-[12px] font-semibold text-white transition-colors hover:bg-[#385a43]"
            >
              Open Intent Workspace
              <ArrowUpRight size={16} />
            </Link>

            <div className="mt-10 flex flex-wrap items-center gap-x-6 gap-y-3 border-t border-[#d8e1d5] pt-5">
              <div className="flex items-center gap-2 text-[10px] font-medium text-[#748174]">
                <ShieldCheck size={14} />
                Permission-aware
              </div>
              <div className="flex items-center gap-2 text-[10px] font-medium text-[#748174]">
                <GitBranch size={14} />
                Structured workflows
              </div>
              <div className="flex items-center gap-2 text-[10px] font-medium text-[#748174]">
                <Activity size={14} />
                Auditable execution
              </div>
            </div>
          </div>

          {/* Workflow illustration */}
          <div className="relative hidden min-h-[390px] items-center justify-center border-l border-[#d8e1d5] bg-[#e7ede4] px-7 lg:flex">
            <div className="w-full max-w-[275px]">
              <div className="mb-7 flex items-center justify-between">
                <span className="text-[9px] font-semibold tracking-[1.6px] text-[#879386]">
                  EXECUTION FLOW
                </span>
                <span className="text-[9px] font-medium text-[#78907a]">
                  01 — 04
                </span>
              </div>

              <div className="relative space-y-0">
                {[
                  {
                    icon: Command,
                    title: "Business intent",
                    desc: "Objective received",
                  },
                  {
                    icon: ShieldCheck,
                    title: "Validation",
                    desc: "Permissions checked",
                  },
                  {
                    icon: Workflow,
                    title: "Orchestration",
                    desc: "Operations prepared",
                  },
                  {
                    icon: Activity,
                    title: "Execution",
                    desc: "Results recorded",
                  },
                ].map(({ icon: Icon, title, desc }, index) => (
                  <div key={title} className="relative flex gap-4">
                    <div className="flex flex-col items-center">
                      <div className={`z-10 flex h-9 w-9 items-center justify-center rounded-lg border ${
                        index === 3
                          ? "border-[#294535] bg-[#294535] text-white"
                          : "border-[#d3ddd0] bg-white text-[#5c7861]"
                      }`}>
                        <Icon size={16} />
                      </div>
                      {index !== 3 && (
                        <div className="h-10 w-px bg-[#cbd7c8]" />
                      )}
                    </div>

                    <div className="pb-7">
                      <p className="text-[12px] font-semibold text-[#354438]">
                        {title}
                      </p>
                      <p className="mt-1 text-[10px] text-[#879386]">
                        {desc}
                      </p>
                    </div>
                  </div>
                ))}
              </div>

              <div className="mt-1 flex items-center gap-2 border-t border-[#d5dfd2] pt-4 text-[9px] font-semibold tracking-[1.2px] text-[#70836f]">
                <CircleDot size={12} />
                CONTROLLED EXECUTION PIPELINE
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Capabilities */}
      <section>
        <div className="mb-6 flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <div className="mb-2 text-[10px] font-semibold uppercase tracking-[1.6px] text-[#829181]">
              Platform architecture
            </div>
            <h3 className="text-[19px] font-semibold tracking-[-0.5px] text-[#303c32]">
              Execution capabilities
            </h3>
            <p className="mt-1.5 text-[12px] text-[#929a90]">
              The core architecture behind WebIntentOS.
            </p>
          </div>

          <span className="text-[10px] font-medium tracking-wide text-[#9aa196]">
            FOUR CORE COMPONENTS
          </span>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          {capabilities.map(({ icon: Icon, number, title, desc, accent }) => (
            <div
              key={title}
              className="group border border-[#e3e8e1] bg-white p-5 transition-colors duration-200 hover:border-[#cbd8c9] hover:bg-[#fcfdfb] sm:p-6"
            >
              <div className="flex items-center justify-between">
                <div className={`flex h-10 w-10 items-center justify-center rounded-lg ${accent}`}>
                  <Icon size={19} strokeWidth={1.7} />
                </div>
                <span className="text-[11px] font-medium tabular-nums text-[#b1b9ae]">
                  {number}
                </span>
              </div>

              <h4 className="mt-6 text-[14px] font-semibold text-[#344137]">
                {title}
              </h4>

              <p className="mt-2 max-w-[360px] text-[12px] leading-[1.8] text-[#899287]">
                {desc}
              </p>

              <div className="mt-5 flex items-center justify-between border-t border-[#edf0eb] pt-3">
                <span className="text-[9px] font-semibold uppercase tracking-[1.2px] text-[#a0a89e]">
                  Core capability
                </span>
                <ChevronRight
                  size={15}
                  className="text-[#9da89b] transition-transform group-hover:translate-x-1 group-hover:text-[#54785a]"
                />
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Getting started */}
      <section className="flex flex-col gap-5 border-y border-[#e3e8e1] py-6 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-4">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-[#edf3ed] text-[#64836a]">
            <Terminal size={19} />
          </div>

          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-[14px] font-semibold text-[#354137]">
                Start with an objective
              </h3>
              <span className="rounded border border-[#dfe8dc] bg-[#f3f7f1] px-2 py-0.5 text-[9px] font-semibold tracking-wide text-[#66816a]">
                GET STARTED
              </span>
            </div>

            <p className="mt-1.5 max-w-[480px] text-[12px] leading-[1.8] text-[#899388]">
              Submit a business objective to generate your first executable workflow.
            </p>
          </div>
        </div>

        <Link
          to="/workspace"
          className="inline-flex h-10 shrink-0 items-center justify-center gap-2 rounded-lg border border-[#d9e2d7] bg-white px-4 text-[11px] font-semibold text-[#45634a] transition-colors hover:border-[#9eb49c] hover:bg-[#f5f8f3]"
        >
          Create a workflow
          <ArrowRight size={14} />
        </Link>
      </section>
    </div>
  );
}
