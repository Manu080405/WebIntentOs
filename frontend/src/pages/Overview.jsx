
import { Link } from "react-router-dom";
import {
  ArrowUpRight, Command, Workflow, ShieldCheck,
  Activity, Zap, ArrowRight, CircleDot
} from "lucide-react";

const capabilities = [
  { icon: Command, title: "Intent understanding", desc: "Translate business objectives into structured operations." },
  { icon: ShieldCheck, title: "Permission validation", desc: "Validate every operation before execution." },
  { icon: Workflow, title: "Workflow orchestration", desc: "Execute controlled, ordered business workflows." },
  { icon: Activity, title: "Execution verification", desc: "Track outcomes and maintain an auditable history." },
];

export default function Overview() {
  return (
    <div className="space-y-7">
      <section className="relative overflow-hidden rounded-2xl border border-[#292c3a] bg-gradient-to-br from-[#19172b] to-[#10131d] p-8">
        <div className="relative z-10 max-w-2xl">
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-violet-400/20 bg-violet-400/10 px-3 py-1.5 text-xs text-violet-300">
            <Zap size={13} /> INTENT-DRIVEN EXECUTION
          </div>
          <h2 className="text-3xl font-semibold leading-tight tracking-tight">
            Move from business intent<br />
            <span className="text-violet-400">to actual execution.</span>
          </h2>
          <p className="mt-4 max-w-lg text-sm leading-6 text-slate-400">
            Describe what needs to happen. WebIntentOS builds a workflow,
            validates permissions and executes approved operations.
          </p>
          <Link to="/workspace" className="mt-7 inline-flex items-center gap-2 rounded-lg bg-violet-600 px-5 py-3 text-sm font-medium text-white hover:bg-violet-500">
            Open Intent Workspace <ArrowUpRight size={16} />
          </Link>
        </div>
        <div className="pointer-events-none absolute -right-16 -top-20 h-80 w-80 rounded-full bg-violet-600/10 blur-3xl" />
      </section>

      <section>
        <div className="mb-4">
          <h3 className="text-base font-semibold">Execution capabilities</h3>
          <p className="mt-1 text-xs text-slate-500">The core architecture behind WebIntentOS</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          {capabilities.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="rounded-xl border border-[#252936] bg-[#10131b] p-5">
              <div className="mb-4 grid h-10 w-10 place-items-center rounded-lg bg-violet-500/10 text-violet-400">
                <Icon size={19} />
              </div>
              <h4 className="text-sm font-semibold">{title}</h4>
              <p className="mt-2 text-xs leading-5 text-slate-500">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="rounded-xl border border-[#252936] bg-[#10131b] p-5">
        <div className="flex items-center gap-2">
          <CircleDot size={16} className="text-emerald-400" />
          <h3 className="text-sm font-semibold">Getting started</h3>
        </div>
        <p className="mt-2 text-xs text-slate-500">
          Submit a business objective to generate your first executable workflow.
        </p>
        <Link to="/workspace" className="mt-4 inline-flex items-center gap-2 text-sm text-violet-400 hover:text-violet-300">
          Create a workflow <ArrowRight size={15} />
        </Link>
      </section>
    </div>
  );
}
